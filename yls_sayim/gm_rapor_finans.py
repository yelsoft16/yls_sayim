# -*- coding: utf-8 -*-
"""GM rapor seti — nakit akış, alacak yaşlandırma, müşteri risk, bağlantı teminat."""

import frappe
from frappe.utils import add_days, add_months, date_diff, flt, getdate, nowdate

from yls_sayim.gm_raporlar import donem, kolon, ozet


def _kova_ifade(alan, kirilim):
    if (kirilim or "").lower().startswith("ay"):
        return "DATE_SUB(%s, INTERVAL (DAY(%s) - 1) DAY)" % (alan, alan)
    return "DATE_SUB(%s, INTERVAL WEEKDAY(%s) DAY)" % (alan, alan)


# ------------------------------------------------------------------ 1. nakit akış tahmini
def nakit_akis(filters):
    bugun = getdate(nowdate())
    f = getdate(filters.get("from_date") or bugun)
    t = getdate(filters.get("to_date") or add_months(bugun, 3))
    kirilim = filters.get("kirilim") or "Hafta"

    def seri(tablo):
        alan = "IFNULL(ps.due_date, x.due_date)"
        kova = _kova_ifade(alan, kirilim)
        sql = f"""
            SELECT {kova} AS donem, SUM(IFNULL(ps.outstanding, x.outstanding_amount)) AS tutar,
                   COUNT(DISTINCT x.name) AS adet
            FROM `tab{tablo}` x
            LEFT JOIN `tabPayment Schedule` ps ON ps.parent = x.name AND ps.parenttype = '{tablo}'
            WHERE x.docstatus = 1 AND x.outstanding_amount > 0 AND x.is_return = 0
              AND {alan} BETWEEN %(f)s AND %(t)s
            GROUP BY donem ORDER BY donem
        """
        return frappe.db.sql(sql, {"f": f, "t": t}, as_dict=True)

    tahsil = {getdate(r.donem): r for r in seri("Sales Invoice")}
    odeme = {getdate(r.donem): r for r in seri("Purchase Invoice")}

    # vadesi geçmiş açık kalemler bugünün kovasına yazılır
    gecmis = {}
    for tablo in ("Sales Invoice", "Purchase Invoice"):
        rows = frappe.db.sql(f"""
            SELECT SUM(outstanding_amount) AS tutar, COUNT(*) AS adet
            FROM `tab{tablo}` WHERE docstatus = 1 AND outstanding_amount > 0 AND is_return = 0
              AND IFNULL(due_date, posting_date) < %(f)s
        """, {"f": f}, as_dict=True)[0]
        gecmis[tablo] = rows

    donemler = sorted(set(list(tahsil.keys()) + list(odeme.keys())))
    if gecmis["Sales Invoice"]["tutar"] or gecmis["Purchase Invoice"]["tutar"]:
        donemler = [f] + [d for d in donemler if d != f]

    rows, kum = [], 0.0
    for d in donemler:
        th = flt((tahsil.get(d) or {}).get("tutar"))
        od = flt((odeme.get(d) or {}).get("tutar"))
        if d == f:
            th += flt(gecmis["Sales Invoice"]["tutar"])
            od += flt(gecmis["Purchase Invoice"]["tutar"])
        net = th - od
        kum += net
        rows.append({
            "donem": d,
            "tahsilat": flt(th, 2),
            "odeme": flt(od, 2),
            "net": flt(net, 2),
            "kumulatif": flt(kum, 2),
            "gecmis_tahsilat": flt(gecmis["Sales Invoice"]["tutar"], 2) if d == f else 0,
        })

    columns = [
        kolon("Vade Dönemi", "donem", "Date", 105),
        kolon("Beklenen Tahsilat", "tahsilat", "Currency", 150),
        kolon("Beklenen Ödeme", "odeme", "Currency", 150),
        kolon("Net Nakit", "net", "Currency", 140),
        kolon("Kümülatif", "kumulatif", "Currency", 145),
        kolon("Vadesi Geçmiş Tahsilat", "gecmis_tahsilat", "Currency", 165),
    ]
    gelecek = frappe.db.sql("""
        SELECT (SELECT COUNT(*) FROM `tabSales Invoice` WHERE docstatus=1 AND outstanding_amount>0 AND due_date > %(f)s)
             + (SELECT COUNT(*) FROM `tabPurchase Invoice` WHERE docstatus=1 AND outstanding_amount>0 AND due_date > %(f)s)
    """, {"f": f})[0][0]
    mesaj = None
    if not gelecek:
        mesaj = ("Sistemde vadesi ileri tarihli açık fatura yok; tüm açık bakiyeler vadesi geçmiş durumda. "
                 "Bu nedenle tahsilat/ödeme planı tek kovada (ilk dönem) toplanmıştır.")

    summary = [
        ozet("Dönem Tahsilat", flt(sum(r["tahsilat"] for r in rows), 2), "Currency", "Green"),
        ozet("Dönem Ödeme", flt(sum(r["odeme"] for r in rows), 2), "Currency", "Red"),
        ozet("Net Nakit", flt(sum(r["net"] for r in rows), 2), "Currency", "Blue"),
        ozet("Vadesi Geçmiş Alacak", flt(gecmis["Sales Invoice"]["tutar"], 2), "Currency", "Orange"),
        ozet("Vadesi Geçmiş Borç", flt(gecmis["Purchase Invoice"]["tutar"], 2), "Currency", "Grey"),
    ]
    return columns, rows, mesaj, None, summary


# ------------------------------------------------------------------ 2. alacak yaşlandırma
def alacak_yaslandirma(filters):
    bugun = getdate(nowdate())
    kosul = ""
    p = {"bugun": bugun}
    if filters.get("customer"):
        kosul = " AND si.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    veri = frappe.db.sql("""
        SELECT si.customer, si.customer_name, si.outstanding_amount,
               DATEDIFF(%(bugun)s, IFNULL(si.due_date, si.posting_date)) AS gun
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1 AND si.outstanding_amount <> 0
    """ + kosul, p, as_dict=True)

    kova = {}
    for d in veri:
        c = d.customer
        k = kova.setdefault(c, {"customer": c, "customer_name": d.customer_name, "vadesiz": 0.0,
                                "g1_30": 0.0, "g31_60": 0.0, "g61_90": 0.0, "g90": 0.0,
                                "toplam": 0.0, "vadesi_gecmis": 0.0, "en_eski": 0})
        tutar = flt(d.outstanding_amount)
        gun = int(d.gun or 0)
        k["toplam"] += tutar
        k["en_eski"] = max(k["en_eski"], gun)
        if gun <= 0:
            k["vadesiz"] += tutar
        elif gun <= 30:
            k["g1_30"] += tutar
            k["vadesi_gecmis"] += tutar
        elif gun <= 60:
            k["g31_60"] += tutar
            k["vadesi_gecmis"] += tutar
        elif gun <= 90:
            k["g61_90"] += tutar
            k["vadesi_gecmis"] += tutar
        else:
            k["g90"] += tutar
            k["vadesi_gecmis"] += tutar

    rows = []
    for k in kova.values():
        gecikme_orani = (k["vadesi_gecmis"] / k["toplam"] * 100) if k["toplam"] else 0
        rows.append({
            "customer": k["customer"],
            "customer_name": k["customer_name"],
            "vadesiz": flt(k["vadesiz"], 2),
            "g1_30": flt(k["g1_30"], 2),
            "g31_60": flt(k["g31_60"], 2),
            "g61_90": flt(k["g61_90"], 2),
            "g90": flt(k["g90"], 2),
            "vadesi_gecmis": flt(k["vadesi_gecmis"], 2),
            "toplam": flt(k["toplam"], 2),
            "gecikme_orani": flt(gecikme_orani, 2),
            "en_eski": k["en_eski"],
        })
    rows.sort(key=lambda r: r["vadesi_gecmis"], reverse=True)

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 235),
        kolon("Vadesi Gelmemiş", "vadesiz", "Currency", 135),
        kolon("1-30 Gün", "g1_30", "Currency", 120),
        kolon("31-60 Gün", "g31_60", "Currency", 120),
        kolon("61-90 Gün", "g61_90", "Currency", 120),
        kolon("90+ Gün", "g90", "Currency", 120),
        kolon("Vadesi Geçmiş", "vadesi_gecmis", "Currency", 140),
        kolon("Toplam Alacak", "toplam", "Currency", 140),
        kolon("Gecikme %", "gecikme_orani", "Percent", 95),
        kolon("En Eski (gün)", "en_eski", "Int", 110, disable_total=1),
    ]
    t_top = sum(r["toplam"] for r in rows)
    t_gec = sum(r["vadesi_gecmis"] for r in rows)
    summary = [
        ozet("Toplam Alacak", flt(t_top, 2)),
        ozet("Vadesi Geçmiş", flt(t_gec, 2), "Currency", "Red"),
        ozet("Gecikme Oranı", flt(t_gec / t_top * 100, 2) if t_top else 0, "Percent", "Orange"),
        ozet("90+ Gün", flt(sum(r["g90"] for r in rows), 2), "Currency", "Red"),
        ozet("Müşteri Sayısı", len(rows), "Int", "Blue"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 3. müşteri risk
def musteri_risk(filters):
    bugun = getdate(nowdate())
    esik = flt(filters.get("risk_esigi") or 2000000)
    kosul = ""
    p = {"bugun": bugun}
    if filters.get("customer"):
        kosul = " AND si.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    acik = {r.customer: r for r in frappe.db.sql("""
        SELECT si.customer, si.customer_name, SUM(si.outstanding_amount) AS acik,
               SUM(CASE WHEN IFNULL(si.due_date, si.posting_date) < %(bugun)s THEN si.outstanding_amount ELSE 0 END) AS gecmis,
               MAX(DATEDIFF(%(bugun)s, IFNULL(si.due_date, si.posting_date))) AS en_eski
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1 AND si.outstanding_amount <> 0
    """ + kosul + " GROUP BY si.customer, si.customer_name", p, as_dict=True)}

    cek = {r.party: r for r in frappe.db.sql("""
        SELECT pe.party, SUM(pe.base_paid_amount) AS portfoy,
               SUM(CASE WHEN pe.reference_date < %(bugun)s THEN pe.base_paid_amount ELSE 0 END) AS vadesi_gecen
        FROM `tabPayment Entry` pe
        WHERE pe.docstatus = 1 AND pe.payment_type = 'Receive'
          AND pe.mode_of_payment IN ('ÇEK', 'SENET')
        GROUP BY pe.party
    """, p, as_dict=True)}

    ciro = {r.customer: flt(r.tutar) for r in frappe.db.sql("""
        SELECT si.customer, SUM(si.base_net_total) AS tutar
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1 AND si.posting_date >= DATE_SUB(%(bugun)s, INTERVAL 12 MONTH)
    """ + kosul + " GROUP BY si.customer", p, as_dict=True)}

    isimler = {r.customer: r.customer_name for r in frappe.db.sql("SELECT name AS customer, customer_name FROM `tabCustomer`", as_dict=True)}
    rows = []
    for c in set(list(acik.keys()) + list(cek.keys())):
        a = acik.get(c)
        k = cek.get(c)
        acik_t = flt((a or {}).get("acik"))
        gecmis = flt((a or {}).get("gecmis"))
        portfoy = flt((k or {}).get("portfoy"))
        vadesi_gecen_cek = flt((k or {}).get("vadesi_gecen"))
        oran = (gecmis / acik_t * 100) if acik_t else 0
        if gecmis >= esik or oran >= 50:
            risk = "Yüksek"
        elif oran >= 20 or vadesi_gecen_cek > 0:
            risk = "Orta"
        elif gecmis > 0:
            risk = "İzle"
        else:
            risk = "Düşük"
        rows.append({
            "customer": c,
            "customer_name": (a or {}).get("customer_name") or isimler.get(c) or c,
            "acik": flt(acik_t, 2),
            "gecmis": flt(gecmis, 2),
            "cekim_gecikme": flt(oran, 2),
            "portfoy": flt(portfoy, 2),
            "vadesi_gecen_cek": flt(vadesi_gecen_cek, 2),
            "ciro": flt(ciro.get(c), 2),
            "en_eski": int((a or {}).get("en_eski") or 0),
            "risk": risk,
        })
    rows.sort(key=lambda r: r["gecmis"], reverse=True)

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 235),
        kolon("Açık Hesap", "acik", "Currency", 140),
        kolon("Vadesi Geçmiş", "gecmis", "Currency", 140),
        kolon("Gecikme %", "cekim_gecikme", "Percent", 95),
        kolon("Çek/Senet Portföyü", "portfoy", "Currency", 155),
        kolon("Vadesi Geçen Çek", "vadesi_gecen_cek", "Currency", 145),
        kolon("Son 12 Ay Ciro", "ciro", "Currency", 140),
        kolon("En Eski Gecikme (gün)", "en_eski", "Int", 130, disable_total=1),
        kolon("Risk", "risk", "Data", 90),
    ]
    summary = [
        ozet("Açık Hesap", flt(sum(r["acik"] for r in rows), 2)),
        ozet("Vadesi Geçmiş", flt(sum(r["gecmis"] for r in rows), 2), "Currency", "Red"),
        ozet("Yüksek Risk", len([r for r in rows if r["risk"] == "Yüksek"]), "Int", "Red"),
        ozet("Orta Risk", len([r for r in rows if r["risk"] == "Orta"]), "Int", "Orange"),
        ozet("Çek Portföyü", flt(sum(r["portfoy"] for r in rows), 2), "Currency", "Blue"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 4. bağlantı çek / teminat
def baglanti_ceke_teminat(filters):
    f, t = donem(filters, 365)
    p = {"f": f, "t": t, "etiket": "%BAĞLANT%"}
    kosul = ""
    if filters.get("customer"):
        kosul = " AND so.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    baglanti = frappe.db.sql("""
        SELECT so.customer, so.customer_name,
               SUM(soi.qty) AS qty, SUM(soi.delivered_qty) AS teslim,
               SUM(soi.amount) AS bedel, SUM(soi.delivered_qty * soi.rate) AS sevk_tutar
        FROM `tabSales Order` so
        JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1 AND so._user_tags LIKE %(etiket)s
    """ + kosul + " GROUP BY so.customer, so.customer_name", p, as_dict=True)

    cekler = {r.party: r for r in frappe.db.sql("""
        SELECT pe.party, SUM(pe.base_paid_amount) AS teminat
        FROM `tabPayment Entry` pe
        WHERE pe.docstatus = 1 AND pe.payment_type = 'Receive'
          AND pe.mode_of_payment IN ('ÇEK', 'SENET')
          AND pe.posting_date BETWEEN %(f)s AND %(t)s
        GROUP BY pe.party
    """, p, as_dict=True)}

    rows = []
    for d in baglanti:
        teminat = flt((cekler.get(d.customer) or {}).get("teminat"))
        bedel = flt(d.bedel)
        oran = (teminat / bedel * 100) if bedel else 0
        acik = bedel - teminat
        rows.append({
            "customer": d.customer,
            "customer_name": d.customer_name,
            "qty": flt(d.qty),
            "teslim": flt(d.teslim),
            "bedel": flt(bedel, 2),
            "teminat": flt(teminat, 2),
            "oran": flt(oran, 2),
            "acik": flt(acik, 2),
            "durum": "Tamamlandı" if acik <= 0 else "Açık Var",
        })
    rows.sort(key=lambda r: r["acik"], reverse=True)

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 235),
        kolon("Bağlantı Miktarı", "qty", "Float", 135, precision=0, disable_total=1),
        kolon("Sevk Edilen", "teslim", "Float", 115, precision=0, disable_total=1),
        kolon("Bağlantı Bedeli", "bedel", "Currency", 145),
        kolon("Çek/Senet Teminatı", "teminat", "Currency", 155),
        kolon("Karşılama %", "oran", "Percent", 110),
        kolon("Açık Tutar", "acik", "Currency", 140),
        kolon("Durum", "durum", "Data", 105),
    ]
    bedel = sum(r["bedel"] for r in rows)
    tem = sum(r["teminat"] for r in rows)
    summary = [
        ozet("Bağlantı Bedeli", flt(bedel, 2)),
        ozet("Teminat", flt(tem, 2), "Currency", "Green"),
        ozet("Karşılama", flt(tem / bedel * 100, 2) if bedel else 0, "Percent", "Blue"),
        ozet("Açık Tutar", flt(bedel - tem, 2), "Currency", "Red"),
        ozet("Müşteri Sayısı", len(rows), "Int", "Grey"),
    ]
    return columns, rows, None, None, summary
