# -*- coding: utf-8 -*-
"""GM rapor seti — satın alma, tedarikçi, stok yaşlandırma, hareketsiz stok."""

import frappe
from frappe.utils import date_diff, flt, getdate, nowdate

from yls_sayim.gm_raporlar import donem, kolon, ozet


# ------------------------------------------------------------------ 1. açık satın alma siparişleri
def acik_satinalma(filters):
    bugun = getdate(nowdate())
    p = {"bugun": bugun}
    kosul = ""
    if filters.get("supplier"):
        kosul = " AND po.supplier = %(tedarikci)s"
        p["tedarikci"] = filters["supplier"]

    veri = frappe.db.sql("""
        SELECT po.name AS po, po.transaction_date, po.supplier, po.supplier_name, po.status,
               poi.item_code, poi.item_name, poi.qty, poi.received_qty, poi.uom,
               (poi.qty - poi.received_qty) AS kalan, poi.schedule_date,
               DATEDIFF(%(bugun)s, poi.schedule_date) AS gecikme,
               poi.rate, poi.amount
        FROM `tabPurchase Order` po
        JOIN `tabPurchase Order Item` poi ON poi.parent = po.name
        WHERE po.docstatus = 1 AND po.status NOT IN ('Closed', 'Completed', 'Cancelled')
          AND (poi.qty - poi.received_qty) > 0
    """ + kosul + " ORDER BY poi.schedule_date ASC, po.name ASC", p, as_dict=True)

    sadece_geciken = int(filters.get("sadece_geciken") or 0)
    rows, tkalan_deger, geciken, tgecikme = [], 0.0, 0, 0
    for d in veri:
        gecikme = int(d.gecikme or 0)
        if sadece_geciken and gecikme <= 0:
            continue
        kalan = flt(d.kalan)
        kalan_deger = kalan * flt(d.rate)
        tkalan_deger += kalan_deger
        if gecikme > 0:
            geciken += 1
            tgecikme += gecikme
        rows.append({
            "po": d.po,
            "transaction_date": d.transaction_date,
            "supplier": d.supplier,
            "supplier_name": d.supplier_name,
            "item_code": d.item_code,
            "item_name": d.item_name,
            "qty": flt(d.qty),
            "received_qty": flt(d.received_qty),
            "kalan": kalan,
            "uom": d.uom,
            "schedule_date": d.schedule_date,
            "gecikme": gecikme,
            "kalan_deger": flt(kalan_deger, 2),
            "durum": "GECİKMİŞ" if gecikme > 0 else "Bekliyor",
        })

    columns = [
        kolon("Sipariş", "po", "Link", 145, options="Purchase Order"),
        kolon("Sipariş Tarihi", "transaction_date", "Date", 110),
        kolon("Tedarikçi", "supplier", "Link", 140, options="Supplier"),
        kolon("Tedarikçi Adı", "supplier_name", "Data", 200),
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 200),
        kolon("Miktar", "qty", "Float", 95, disable_total=1),
        kolon("Teslim Alınan", "received_qty", "Float", 110, disable_total=1),
        kolon("Kalan", "kalan", "Float", 95, disable_total=1),
        kolon("Birim", "uom", "Data", 70),
        kolon("Termin", "schedule_date", "Date", 100),
        kolon("Gecikme (gün)", "gecikme", "Int", 105, disable_total=1),
        kolon("Kalan Tutar", "kalan_deger", "Currency", 130),
        kolon("Durum", "durum", "Data", 105),
    ]
    summary = [
        ozet("Açık Kalem", len(rows), "Int", "Orange"),
        ozet("Geciken Kalem", geciken, "Int", "Red"),
        ozet("Ort. Gecikme (gün)", flt(tgecikme / geciken, 1) if geciken else 0, "Float", "Orange"),
        ozet("Kalan Tutar", flt(tkalan_deger, 2), "Currency", "Blue"),
        ozet("Tedarikçi", len({r["supplier"] for r in rows}), "Int", "Grey"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 2. satın alma fiyat değişim
def alim_fiyat_degisim(filters):
    f, t = donem(filters, 180)
    p = {"f": f, "t": t}
    kosul = ""
    if filters.get("item_group"):
        kosul = " AND i.item_group = %(grup)s"
        p["grup"] = filters["item_group"]

    veri = frappe.db.sql("""
        SELECT pii.item_code, pii.item_name, i.item_group, pii.uom,
               pi.posting_date, pi.supplier, pi.supplier_name,
               (pii.base_net_amount / NULLIF(pii.qty, 0)) AS birim_fiyat, pii.qty
        FROM `tabPurchase Invoice` pi
        JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        JOIN `tabItem` i ON i.name = pii.item_code
        WHERE pi.docstatus = 1 AND pi.is_return = 0 AND pi.posting_date BETWEEN %(f)s AND %(t)s
          AND pii.qty > 0 AND i.is_stock_item = 1
    """ + kosul + " ORDER BY pii.item_code, pi.posting_date DESC, pi.name DESC", p, as_dict=True)

    min_degisim = abs(flt(filters.get("min_degisim")))
    kova = {}
    for d in veri:
        k = kova.setdefault(d.item_code, {"item_code": d.item_code, "item_name": d.item_name,
                                          "item_group": d.item_group, "uom": d.uom, "hareket": 0,
                                          "fiyatlar": []})
        k["hareket"] += 1
        k["fiyatlar"].append(d)

    rows = []
    for k in kova.values():
        fiyatlar = k["fiyatlar"]
        son = fiyatlar[0]
        onceki = fiyatlar[1] if len(fiyatlar) > 1 else None
        son_f = flt(son.birim_fiyat)
        onceki_f = flt(onceki.birim_fiyat) if onceki else 0
        degisim = ((son_f - onceki_f) / onceki_f * 100) if onceki_f else None
        if degisim is not None and min_degisim and abs(degisim) < min_degisim:
            continue
        tutarlar = [flt(x.birim_fiyat) for x in fiyatlar]
        rows.append({
            "item_code": k["item_code"],
            "item_name": k["item_name"],
            "item_group": k["item_group"],
            "uom": k["uom"],
            "onceki_fiyat": flt(onceki_f, 2),
            "son_fiyat": flt(son_f, 2),
            "degisim_tl": flt(son_f - onceki_f, 2) if onceki else None,
            "degisim": flt(degisim, 2) if degisim is not None else None,
            "onceki_tarih": onceki.posting_date if onceki else None,
            "son_tarih": son.posting_date,
            "tedarikci": son.supplier_name or son.supplier,
            "hareket": k["hareket"],
            "en_dusuk": flt(min(tutarlar), 2),
            "en_yuksek": flt(max(tutarlar), 2),
        })
    rows.sort(key=lambda r: (r["degisim"] is None, -(r["degisim"] or 0)))

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 235),
        kolon("Ürün Grubu", "item_group", "Data", 130),
        kolon("Birim", "uom", "Data", 70),
        kolon("Önceki Fiyat", "onceki_fiyat", "Currency", 120, disable_total=1),
        kolon("Son Fiyat", "son_fiyat", "Currency", 120, disable_total=1),
        kolon("Değişim (TL)", "degisim_tl", "Currency", 120, disable_total=1),
        kolon("Değişim %", "degisim", "Percent", 95, disable_total=1),
        kolon("Önceki Alım", "onceki_tarih", "Date", 105),
        kolon("Son Alım", "son_tarih", "Date", 105),
        kolon("Tedarikçi", "tedarikci", "Data", 200),
        kolon("Alım Adedi", "hareket", "Int", 95, disable_total=1),
        kolon("Dönem En Düşük", "en_dusuk", "Currency", 130, disable_total=1),
        kolon("Dönem En Yüksek", "en_yuksek", "Currency", 130, disable_total=1),
    ]
    artan = len([r for r in rows if (r["degisim"] or 0) > 0])
    azalan = len([r for r in rows if (r["degisim"] or 0) < 0])
    summary = [
        ozet("Kalem Sayısı", len(rows), "Int", "Blue"),
        ozet("Fiyatı Artan", artan, "Int", "Red"),
        ozet("Fiyatı Düşen", azalan, "Int", "Green"),
        ozet("Ort. Değişim", flt(sum(r["degisim"] or 0 for r in rows) / len(rows), 2) if rows else 0, "Percent", "Orange"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 3. tedarikçi performans
def tedarikci_performans(filters):
    f, t = donem(filters, 365)
    p = {"f": f, "t": t}
    kosul = ""
    if filters.get("supplier"):
        kosul = " AND po.supplier = %(tedarikci)s"
        p["tedarikci"] = filters["supplier"]

    siparis = {r.supplier: r for r in frappe.db.sql("""
        SELECT po.supplier, po.supplier_name, COUNT(*) AS po_adet, SUM(po.base_net_total) AS po_tutar
        FROM `tabPurchase Order` po
        WHERE po.docstatus = 1 AND po.transaction_date BETWEEN %(f)s AND %(t)s
    """ + kosul + " GROUP BY po.supplier, po.supplier_name", p, as_dict=True)}

    teslim = {r.supplier: r for r in frappe.db.sql("""
        SELECT po.supplier, COUNT(*) AS kalem,
               AVG(DATEDIFF(pr.posting_date, poi.schedule_date)) AS ort_gecikme,
               SUM(CASE WHEN pr.posting_date > poi.schedule_date THEN 1 ELSE 0 END) AS geciken,
               MAX(pr.posting_date) AS son_teslim
        FROM `tabPurchase Receipt` pr
        JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        JOIN `tabPurchase Order Item` poi ON poi.name = pri.purchase_order_item
        JOIN `tabPurchase Order` po ON po.name = poi.parent
        WHERE pr.docstatus = 1 AND pr.posting_date BETWEEN %(f)s AND %(t)s
    """ + kosul.replace("po.supplier", "po.supplier") + " GROUP BY po.supplier", p, as_dict=True)}

    iade = {r.supplier: r for r in frappe.db.sql("""
        SELECT pi.supplier, COUNT(*) AS iade_adet, SUM(pi.base_net_total) AS iade_tutar
        FROM `tabPurchase Invoice` pi
        WHERE pi.docstatus = 1 AND pi.is_return = 1 AND pi.posting_date BETWEEN %(f)s AND %(t)s
        GROUP BY pi.supplier
    """, p, as_dict=True)}

    alim = {r.supplier: r for r in frappe.db.sql("""
        SELECT pi.supplier, SUM(pi.base_net_total) AS alim_tutar, COUNT(*) AS fatura_adet,
               MAX(pi.posting_date) AS son_alim
        FROM `tabPurchase Invoice` pi
        WHERE pi.docstatus = 1 AND pi.is_return = 0 AND pi.posting_date BETWEEN %(f)s AND %(t)s
    """ + kosul.replace("po.supplier", "pi.supplier") + " GROUP BY pi.supplier", p, as_dict=True)}

    rows = []
    for s in set(list(siparis.keys()) + list(alim.keys()) + list(teslim.keys())):
        sp = siparis.get(s) or {}
        te = teslim.get(s) or {}
        ia = iade.get(s) or {}
        al = alim.get(s) or {}
        kalem = int(te.get("kalem") or 0)
        geciken = int(te.get("geciken") or 0)
        gecikme_orani = (geciken / kalem * 100) if kalem else 0
        alim_tutar = flt(al.get("alim_tutar"))
        iade_tutar = abs(flt(ia.get("iade_tutar")))
        iade_orani = (iade_tutar / alim_tutar * 100) if alim_tutar else 0
        ort_gecikme = flt(te.get("ort_gecikme"), 1)
        if gecikme_orani >= 50 or iade_orani >= 10:
            durum = "Riskli"
        elif gecikme_orani >= 20 or ort_gecikme > 7:
            durum = "İzle"
        else:
            durum = "İyi"
        rows.append({
            "supplier": s,
            "supplier_name": sp.get("supplier_name") or s,
            "po_adet": int(sp.get("po_adet") or 0),
            "po_tutar": flt(sp.get("po_tutar"), 2),
            "alim_tutar": flt(alim_tutar, 2),
            "fatura_adet": int(al.get("fatura_adet") or 0),
            "teslim_kalem": kalem,
            "ort_gecikme": ort_gecikme,
            "gecikme_orani": flt(gecikme_orani, 1),
            "iade_tutar": flt(iade_tutar, 2),
            "iade_orani": flt(iade_orani, 1),
            "son_alim": al.get("son_alim") or te.get("son_teslim"),
            "durum": durum,
        })
    rows.sort(key=lambda r: r["alim_tutar"], reverse=True)

    columns = [
        kolon("Tedarikçi", "supplier", "Link", 150, options="Supplier"),
        kolon("Tedarikçi Adı", "supplier_name", "Data", 220),
        kolon("PO Adedi", "po_adet", "Int", 90, disable_total=1),
        kolon("PO Tutarı", "po_tutar", "Currency", 135),
        kolon("Alım Tutarı", "alim_tutar", "Currency", 135),
        kolon("Fatura", "fatura_adet", "Int", 80, disable_total=1),
        kolon("Teslim Kalemi", "teslim_kalem", "Int", 110, disable_total=1),
        kolon("Ort. Gecikme (gün)", "ort_gecikme", "Float", 135, disable_total=1),
        kolon("Geciken Teslim %", "gecikme_orani", "Percent", 130, disable_total=1),
        kolon("İade Tutarı", "iade_tutar", "Currency", 125),
        kolon("İade %", "iade_orani", "Percent", 90, disable_total=1),
        kolon("Son Alım", "son_alim", "Date", 105),
        kolon("Durum", "durum", "Data", 95),
    ]
    summary = [
        ozet("Tedarikçi", len(rows), "Int", "Blue"),
        ozet("Alım Tutarı", flt(sum(r["alim_tutar"] for r in rows), 2)),
        ozet("Riskli", len([r for r in rows if r["durum"] == "Riskli"]), "Int", "Red"),
        ozet("İzle", len([r for r in rows if r["durum"] == "İzle"]), "Int", "Orange"),
        ozet("İade Tutarı", flt(sum(r["iade_tutar"] for r in rows), 2), "Currency", "Grey"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 4. stok yaşlandırma (FIFO)
def stok_yaslandirma(filters):
    bugun = getdate(nowdate())
    p = {}
    kosul = ""
    if filters.get("item_group"):
        kosul += " AND i.item_group = %(grup)s"
        p["grup"] = filters["item_group"]
    wh_kosul = ""
    if filters.get("warehouse"):
        wh_kosul = " AND b.warehouse = %(depo)s"
        p["depo"] = filters["warehouse"]

    stok = frappe.db.sql("""
        SELECT i.name AS item_code, i.item_name, i.item_group, i.stock_uom,
               SUM(b.actual_qty) AS qty, SUM(b.stock_value) AS deger
        FROM `tabBin` b
        JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
    """ + kosul + wh_kosul + " GROUP BY i.name, i.item_name, i.item_group, i.stock_uom", p, as_dict=True)
    if not stok:
        return [], [], None, None, [ozet("Stok", 0, "Int", "Grey")]

    kodlar = [s.item_code for s in stok]
    yer = ", ".join(["%s"] * len(kodlar))
    hareketler = frappe.db.sql("""
        SELECT sle.item_code, sle.posting_date, sle.actual_qty
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled = 0 AND sle.item_code IN (%s)
        ORDER BY sle.item_code, sle.posting_date ASC, sle.creation ASC
    """ % yer, kodlar, as_dict=True)

    fifo = {}
    for h in hareketler:
        katman = fifo.setdefault(h.item_code, [])
        q = flt(h.actual_qty)
        if q > 0:
            katman.append([getdate(h.posting_date), q])
        elif q < 0:
            kalan = -q
            while kalan > 0 and katman:
                if katman[0][1] <= kalan:
                    kalan -= katman[0][1]
                    katman.pop(0)
                else:
                    katman[0][1] -= kalan
                    kalan = 0

    rows, t90 = [], 0.0
    for s in stok:
        qty = flt(s.qty)
        deger = flt(s.deger)
        birim = deger / qty if qty else 0
        katman = fifo.get(s.item_code, [])
        kalan = qty
        k0_30 = k31_60 = k61_90 = k90 = 0.0
        en_eski = None
        for tarih, miktar in katman:
            if kalan <= 0:
                break
            m = min(miktar, kalan)
            kalan -= m
            gun = date_diff(bugun, tarih)
            en_eski = tarih if en_eski is None else min(en_eski, tarih)
            if gun <= 30:
                k0_30 += m
            elif gun <= 60:
                k31_60 += m
            elif gun <= 90:
                k61_90 += m
            else:
                k90 += m
        if kalan > 0:  # katman yetmedi (açılış kaydı yok) → 90+ say
            k90 += kalan
        t90 += k90 * birim
        rows.append({
            "item_code": s.item_code,
            "item_name": s.item_name,
            "item_group": s.item_group,
            "stock_uom": s.stock_uom,
            "qty": flt(qty),
            "deger": flt(deger, 2),
            "birim": flt(birim, 2),
            "k0_30": flt(k0_30),
            "k31_60": flt(k31_60),
            "k61_90": flt(k61_90),
            "k90": flt(k90),
            "k90_deger": flt(k90 * birim, 2),
            "en_eski": en_eski,
            "gun": date_diff(bugun, en_eski) if en_eski else None,
        })
    rows.sort(key=lambda r: r["k90_deger"], reverse=True)

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 215),
        kolon("Ürün Grubu", "item_group", "Data", 125),
        kolon("Birim", "stock_uom", "Data", 70),
        kolon("Stok", "qty", "Float", 100, disable_total=1),
        kolon("Değer", "deger", "Currency", 125),
        kolon("0-30 Gün", "k0_30", "Float", 100, disable_total=1),
        kolon("31-60 Gün", "k31_60", "Float", 100, disable_total=1),
        kolon("61-90 Gün", "k61_90", "Float", 100, disable_total=1),
        kolon("90+ Gün", "k90", "Float", 100, disable_total=1),
        kolon("90+ Değer", "k90_deger", "Currency", 125),
        kolon("En Eski Giriş", "en_eski", "Date", 115),
        kolon("Yaş (gün)", "gun", "Int", 95, disable_total=1),
    ]
    summary = [
        ozet("Kalem", len(rows), "Int", "Blue"),
        ozet("Stok Değeri", flt(sum(r["deger"] for r in rows), 2)),
        ozet("90+ Gün Değeri", flt(t90, 2), "Currency", "Red"),
        ozet("90+ Kalem", len([r for r in rows if r["k90"] > 0]), "Int", "Orange"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 5. hareketsiz stok
def hareketsiz_stok(filters):
    gun_esik = int(filters.get("gun") or 90)
    bugun = getdate(nowdate())
    p = {}
    kosul = ""
    if filters.get("item_group"):
        kosul = " AND i.item_group = %(grup)s"
        p["grup"] = filters["item_group"]

    stok = frappe.db.sql("""
        SELECT i.name AS item_code, i.item_name, i.item_group, i.stock_uom,
               SUM(b.actual_qty) AS qty, SUM(b.stock_value) AS deger
        FROM `tabBin` b JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
    """ + kosul + " GROUP BY i.name, i.item_name, i.item_group, i.stock_uom", p, as_dict=True)

    son_cikis = {r.item_code: r for r in frappe.db.sql("""
        SELECT item_code, MAX(posting_date) AS son_tarih
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND actual_qty < 0
        GROUP BY item_code
    """, as_dict=True)}
    son_12ay = {r.item_code: flt(r.qty) for r in frappe.db.sql("""
        SELECT item_code, SUM(ABS(actual_qty)) AS qty
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND actual_qty < 0 AND posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        GROUP BY item_code
    """, as_dict=True)}

    rows = []
    for s in stok:
        sc = son_cikis.get(s.item_code)
        son_tarih = getdate(sc.son_tarih) if sc and sc.son_tarih else None
        gun = date_diff(bugun, son_tarih) if son_tarih else 9999
        if gun < gun_esik:
            continue
        rows.append({
            "item_code": s.item_code,
            "item_name": s.item_name,
            "item_group": s.item_group,
            "stock_uom": s.stock_uom,
            "qty": flt(s.qty),
            "deger": flt(s.deger, 2),
            "son_cikis": son_tarih,
            "gun": gun if son_tarih else None,
            "cikis_12ay": son_12ay.get(s.item_code, 0.0),
            "durum": "Hareketsiz" if (gun if son_tarih else 9999) >= 180 else "Yavaş",
        })
    rows.sort(key=lambda r: r["deger"], reverse=True)

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 230),
        kolon("Ürün Grubu", "item_group", "Data", 130),
        kolon("Birim", "stock_uom", "Data", 70),
        kolon("Stok", "qty", "Float", 105, disable_total=1),
        kolon("Stok Değeri", "deger", "Currency", 135),
        kolon("Son Çıkış", "son_cikis", "Date", 105),
        kolon("Hareketsiz (gün)", "gun", "Int", 130, disable_total=1),
        kolon("Son 12 Ay Çıkış", "cikis_12ay", "Float", 145, disable_total=1),
        kolon("Durum", "durum", "Data", 105),
    ]
    summary = [
        ozet("Kalem", len(rows), "Int", "Orange"),
        ozet("Bağlı Stok Değeri", flt(sum(r["deger"] for r in rows), 2), "Currency", "Red"),
        ozet("Hiç Çıkışı Olmayan", len([r for r in rows if not r["son_cikis"]]), "Int", "Red"),
        ozet("Eşik (gün)", gun_esik, "Int", "Grey"),
    ]
    return columns, rows, None, None, summary
