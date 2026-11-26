# -*- coding: utf-8 -*-
"""GM rapor seti — üretim verimlilik, reçete sapma, kalite, iade, bağlantı portföyü."""

import frappe
from frappe.utils import date_diff, flt, getdate, nowdate

from yls_sayim.gm_raporlar import donem, kolon, ozet

BAGLANTI_ETIKET = "%BAĞLANT%"


def _uretim_maliyet(wo_list):
    """İş emri başına: tüketilen hammadde değeri ve mamul üretim değeri."""
    if not wo_list:
        return {}
    yer = ", ".join(["%s"] * len(wo_list))
    satirlar = frappe.db.sql("""
        SELECT se.work_order AS wo,
               SUM(CASE WHEN sle.actual_qty < 0 THEN ABS(sle.stock_value_difference) ELSE 0 END) AS tuketim,
               SUM(CASE WHEN sle.actual_qty > 0 AND sle.item_code = w.production_item THEN sle.stock_value_difference ELSE 0 END) AS mamul_deger,
               SUM(CASE WHEN sle.actual_qty > 0 AND sle.item_code = w.production_item THEN sle.actual_qty ELSE 0 END) AS mamul_qty,
               MAX(CASE WHEN sle.actual_qty > 0 AND sle.item_code = w.production_item THEN sle.valuation_rate END) AS birim_maliyet
        FROM `tabStock Entry` se
        JOIN `tabStock Ledger Entry` sle ON sle.voucher_no = se.name AND sle.voucher_type = 'Stock Entry'
        JOIN `tabWork Order` w ON w.name = se.work_order
        WHERE se.docstatus = 1 AND se.purpose IN ('Manufacture', 'Repack') AND sle.is_cancelled = 0
          AND se.work_order IN (%s)
        GROUP BY se.work_order
    """ % yer, wo_list, as_dict=True)
    return {r.wo: r for r in satirlar}


def _bom_standart(bom_list):
    if not bom_list:
        return {}
    yer = ", ".join(["%s"] * len(bom_list))
    satirlar = frappe.db.sql("""
        SELECT b.name AS bom, b.quantity,
               SUM(IFNULL(bi.amount, bi.qty * bi.rate)) AS kalem_tutar,
               IFNULL(b.total_cost, 0) AS ek_maliyet
        FROM `tabBOM` b
        LEFT JOIN `tabBOM Item` bi ON bi.parent = b.name
        WHERE b.name IN (%s)
        GROUP BY b.name, b.quantity, b.total_cost
    """ % yer, bom_list, as_dict=True)
    sonuc = {}
    for r in satirlar:
        miktar = flt(r.quantity) or 1
        sonuc[r.bom] = (flt(r.kalem_tutar) + flt(r.ek_maliyet)) / miktar
    return sonuc


# ------------------------------------------------------------------ 1. üretim verimlilik
def uretim_verimlilik(filters):
    f, t = donem(filters, 90)
    p = {"f": f, "t": t}
    kosul = ""
    if filters.get("item_group"):
        kosul = " AND i.item_group = %(grup)s"
        p["grup"] = filters["item_group"]

    veri = frappe.db.sql("""
        SELECT w.name AS wo, w.production_item, w.item_name, i.item_group, w.status,
               w.qty, w.produced_qty, IFNULL(w.process_loss_qty, 0) AS fire,
               w.planned_start_date, w.actual_start_date, w.bom_no
        FROM `tabWork Order` w
        LEFT JOIN `tabItem` i ON i.name = w.production_item
        WHERE w.docstatus = 1 AND w.produced_qty > 0
          AND DATE(IFNULL(w.actual_start_date, w.planned_start_date)) BETWEEN %(f)s AND %(t)s
    """ + kosul + " ORDER BY w.actual_start_date DESC, w.name DESC", p, as_dict=True)

    maliyet = _uretim_maliyet([d.wo for d in veri])
    rows, t_fire, t_plan, t_uretilen, n_eksik = [], 0.0, 0.0, 0.0, 0
    for d in veri:
        m = maliyet.get(d.wo) or {}
        plan = flt(d.qty)
        uretilen = flt(d.produced_qty)
        fire = flt(d.fire)
        tuketim = flt(m.get("tuketim"))
        mamul = flt(m.get("mamul_deger"))
        fire_maliyet = tuketim - mamul
        tamam = (uretilen / plan * 100) if plan else 0
        fire_oran = (fire / (uretilen + fire) * 100) if (uretilen + fire) else 0
        gecikme = date_diff(getdate(d.actual_start_date), getdate(d.planned_start_date)) if d.actual_start_date and d.planned_start_date else 0
        if tamam < 99.5:
            n_eksik += 1
        t_fire += fire
        t_plan += plan
        t_uretilen += uretilen
        rows.append({
            "wo": d.wo,
            "production_item": d.production_item,
            "item_name": d.item_name,
            "item_group": d.item_group,
            "planned_start_date": d.planned_start_date,
            "actual_start_date": d.actual_start_date,
            "gecikme": gecikme,
            "qty": plan,
            "produced_qty": uretilen,
            "eksik": plan - uretilen,
            "tamam": flt(tamam, 2),
            "fire": fire,
            "fire_oran": flt(fire_oran, 2),
            "tuketim": flt(tuketim, 2),
            "mamul_deger": flt(mamul, 2),
            "fire_maliyet": flt(fire_maliyet, 2),
            "verim": "Tam" if tamam >= 99.5 else ("Eksik" if tamam >= 50 else "Düşük"),
        })
    rows.sort(key=lambda r: r["fire_maliyet"], reverse=True)

    columns = [
        kolon("İş Emri", "wo", "Link", 145, options="Work Order"),
        kolon("Ürün Kodu", "production_item", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 215),
        kolon("Ürün Grubu", "item_group", "Data", 125),
        kolon("Plan Başlangıç", "planned_start_date", "Datetime", 145),
        kolon("Gerçek Başlangıç", "actual_start_date", "Datetime", 145),
        kolon("Başlama Gecikmesi (gün)", "gecikme", "Int", 165, disable_total=1),
        kolon("Plan Miktar", "qty", "Float", 105, precision=0, disable_total=1),
        kolon("Üretilen", "produced_qty", "Float", 100, precision=0, disable_total=1),
        kolon("Eksik", "eksik", "Float", 85, precision=0, disable_total=1),
        kolon("Tamamlanma %", "tamam", "Percent", 110),
        kolon("Fire Miktarı", "fire", "Float", 110, precision=0, disable_total=1),
        kolon("Fire %", "fire_oran", "Percent", 85, disable_total=1),
        kolon("Hammadde Tüketimi", "tuketim", "Currency", 150),
        kolon("Mamul Üretim Değeri", "mamul_deger", "Currency", 160),
        kolon("Fire Maliyeti", "fire_maliyet", "Currency", 135),
        kolon("Verim", "verim", "Data", 90),
    ]
    summary = [
        ozet("İş Emri", len(rows), "Int", "Blue"),
        ozet("Plan Miktar", flt(t_plan), "Float", "Grey"),
        ozet("Üretilen", flt(t_uretilen), "Float", "Green"),
        ozet("Eksik Üretim Olan", n_eksik, "Int", "Orange"),
        ozet("Fire Miktarı", flt(t_fire), "Float", "Red"),
        ozet("Fire Maliyeti", flt(sum(r["fire_maliyet"] for r in rows), 2), "Currency", "Red"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 2. reçete maliyet sapma
def recete_maliyet_sapma(filters):
    f, t = donem(filters, 180)
    p = {"f": f, "t": t}
    veri = frappe.db.sql("""
        SELECT w.name AS wo, w.production_item, w.item_name, w.bom_no,
               w.qty, w.produced_qty
        FROM `tabWork Order` w
        WHERE w.docstatus = 1 AND w.produced_qty > 0 AND IFNULL(w.bom_no, '') <> ''
          AND DATE(IFNULL(w.actual_start_date, w.planned_start_date)) BETWEEN %(f)s AND %(t)s
        ORDER BY w.name DESC
    """, p, as_dict=True)

    maliyet = _uretim_maliyet([d.wo for d in veri])
    standart = _bom_standart(list({d.bom_no for d in veri}))

    rows, tetki = [], 0.0
    for d in veri:
        m = maliyet.get(d.wo) or {}
        uretilen = flt(d.produced_qty)
        std_birim = flt(standart.get(d.bom_no))
        gercek_birim = flt(m.get("birim_maliyet"))
        if not gercek_birim and uretilen:
            gercek_birim = flt(m.get("mamul_deger")) / uretilen
        sapma = gercek_birim - std_birim
        sapma_yuzde = (sapma / std_birim * 100) if std_birim else None
        etki = sapma * uretilen
        tetki += etki
        rows.append({
            "wo": d.wo,
            "production_item": d.production_item,
            "item_name": d.item_name,
            "bom_no": d.bom_no,
            "produced_qty": uretilen,
            "std_birim": flt(std_birim, 4),
            "gercek_birim": flt(gercek_birim, 4),
            "sapma": flt(sapma, 4),
            "sapma_yuzde": flt(sapma_yuzde, 2) if sapma_yuzde is not None else None,
            "etki": flt(etki, 2),
            "durum": "Standart Üstü" if sapma > 0 else ("Standart Altı" if sapma < 0 else "Eşit"),
        })
    rows.sort(key=lambda r: r["etki"], reverse=True)

    columns = [
        kolon("İş Emri", "wo", "Link", 145, options="Work Order"),
        kolon("Ürün Kodu", "production_item", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 215),
        kolon("Reçete", "bom_no", "Link", 145, options="BOM"),
        kolon("Üretilen", "produced_qty", "Float", 100, precision=0, disable_total=1),
        kolon("Standart Birim Maliyet", "std_birim", "Currency", 175, disable_total=1),
        kolon("Gerçek Birim Maliyet", "gercek_birim", "Currency", 175, disable_total=1),
        kolon("Sapma (TL/birim)", "sapma", "Currency", 145, disable_total=1),
        kolon("Sapma %", "sapma_yuzde", "Percent", 95, disable_total=1),
        kolon("Toplam Etki", "etki", "Currency", 135),
        kolon("Durum", "durum", "Data", 125),
    ]
    summary = [
        ozet("İş Emri", len(rows), "Int", "Blue"),
        ozet("Toplam Sapma Etkisi", flt(tetki, 2), "Currency", "Red" if tetki > 0 else "Green"),
        ozet("Standart Üstü", len([r for r in rows if r["sapma"] > 0]), "Int", "Red"),
        ozet("Standart Altı", len([r for r in rows if r["sapma"] < 0]), "Int", "Green"),
        ozet("Reçetesiz", 0, "Int", "Grey"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 3. kalite yönetim özeti
def kalite_ozet(filters):
    f, t = donem(filters, 180)
    p = {"f": f, "t": t}
    kalite = {r.item_code: r for r in frappe.db.sql("""
        SELECT qi.item_code, MAX(qi.item_name) AS item_name,
               COUNT(*) AS adet,
               SUM(CASE WHEN qi.status = 'Accepted' THEN 1 ELSE 0 END) AS kabul,
               SUM(CASE WHEN qi.status = 'Rejected' THEN 1 ELSE 0 END) AS red
        FROM `tabQuality Inspection` qi
        WHERE qi.docstatus = 1 AND qi.report_date BETWEEN %(f)s AND %(t)s
        GROUP BY qi.item_code
    """, p, as_dict=True)}

    iade = {r.item_code: r for r in frappe.db.sql("""
        SELECT sii.item_code, MAX(sii.item_name) AS item_name, COUNT(*) AS adet,
               SUM(ABS(sii.stock_qty)) AS miktar, SUM(ABS(sii.base_net_amount)) AS tutar
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` it ON it.name = sii.item_code AND it.is_stock_item = 1
        WHERE si.docstatus = 1 AND si.is_return = 1 AND si.posting_date BETWEEN %(f)s AND %(t)s
        GROUP BY sii.item_code
    """, p, as_dict=True)}

    rows = []
    for kod in set(list(kalite.keys()) + list(iade.keys())):
        k = kalite.get(kod) or {}
        i = iade.get(kod) or {}
        adet = int(k.get("adet") or 0)
        red = int(k.get("red") or 0)
        rows.append({
            "item_code": kod,
            "item_name": k.get("item_name") or i.get("item_name") or kod,
            "qi": adet,
            "kabul": int(k.get("kabul") or 0),
            "red": red,
            "red_oran": flt((red / adet * 100) if adet else 0, 2),
            "iade_adet": int(i.get("adet") or 0),
            "iade_miktar": flt(i.get("miktar")),
            "iade_tutar": flt(i.get("tutar"), 2),
            "durum": "Red" if red or int(i.get("adet") or 0) else "Kabul",
        })
    rows.sort(key=lambda r: (r["iade_tutar"], r["red"]), reverse=True)

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 235),
        kolon("Kalite Kontrol", "qi", "Int", 120, disable_total=1),
        kolon("Kabul", "kabul", "Int", 85, disable_total=1),
        kolon("Red", "red", "Int", 80, disable_total=1),
        kolon("Red %", "red_oran", "Percent", 85, disable_total=1),
        kolon("İade Faturası", "iade_adet", "Int", 110, disable_total=1),
        kolon("İade Miktar", "iade_miktar", "Float", 115, disable_total=1),
        kolon("İade Tutarı", "iade_tutar", "Currency", 130),
        kolon("Durum", "durum", "Data", 90),
    ]
    toplam_qi = sum(r["qi"] for r in rows)
    toplam_red = sum(r["red"] for r in rows)
    summary = [
        ozet("Kalite Kontrol", toplam_qi, "Int", "Blue"),
        ozet("Red", toplam_red, "Int", "Red"),
        ozet("Red Oranı", flt(toplam_red / toplam_qi * 100, 2) if toplam_qi else 0, "Percent", "Orange"),
        ozet("İade Tutarı", flt(sum(r["iade_tutar"] for r in rows), 2), "Currency", "Red"),
        ozet("İade Faturası", sum(r["iade_adet"] for r in rows), "Int", "Grey"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 4. müşteri iade
def musteri_iade(filters):
    f, t = donem(filters, 365)
    p = {"f": f, "t": t}
    kosul = ""
    if filters.get("customer"):
        kosul = " AND si.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    veri = frappe.db.sql("""
        SELECT si.name AS fatura, si.posting_date, si.customer, si.customer_name,
               si.return_against, si.remarks,
               sii.item_code, sii.item_name, sii.stock_qty, sii.uom,
               ABS(sii.base_net_amount) AS tutar
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` it ON it.name = sii.item_code AND it.is_stock_item = 1
        WHERE si.docstatus = 1 AND si.is_return = 1 AND si.posting_date BETWEEN %(f)s AND %(t)s
    """ + kosul + " ORDER BY si.posting_date DESC, si.name DESC", p, as_dict=True)

    ciro = flt(frappe.db.sql("""
        SELECT SUM(base_net_total) FROM `tabSales Invoice`
        WHERE docstatus = 1 AND is_return = 0 AND posting_date BETWEEN %(f)s AND %(t)s
    """, p, as_dict=True)[0].get("SUM(base_net_total)"))

    rows, ttutar = [], 0.0
    for d in veri:
        tutar = flt(d.tutar)
        ttutar += tutar
        rows.append({
            "fatura": d.fatura,
            "posting_date": d.posting_date,
            "customer": d.customer,
            "customer_name": d.customer_name,
            "return_against": d.return_against,
            "item_code": d.item_code,
            "item_name": d.item_name,
            "miktar": flt(d.stock_qty),
            "uom": d.uom,
            "tutar": flt(tutar, 2),
            "neden": (d.remarks or "").replace("\n", " / ")[:200],
        })

    columns = [
        kolon("İade Faturası", "fatura", "Link", 150, options="Sales Invoice"),
        kolon("Tarih", "posting_date", "Date", 95),
        kolon("Müşteri Kodu", "customer", "Link", 125, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 210),
        kolon("Orijinal Fatura", "return_against", "Link", 145, options="Sales Invoice"),
        kolon("Ürün Kodu", "item_code", "Link", 110, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 210),
        kolon("Miktar", "miktar", "Float", 95, disable_total=1),
        kolon("Birim", "uom", "Data", 70),
        kolon("Tutar (KDV Hariç)", "tutar", "Currency", 140),
        kolon("Açıklama", "neden", "Data", 240),
    ]
    summary = [
        ozet("İade Tutarı", flt(ttutar, 2), "Currency", "Red"),
        ozet("İade Satırı", len(rows), "Int", "Orange"),
        ozet("İade Faturası", len({r["fatura"] for r in rows}), "Int", "Grey"),
        ozet("Müşteri", len({r["customer"] for r in rows}), "Int", "Blue"),
        ozet("Ciroya Oranı", flt(ttutar / ciro * 100, 2) if ciro else 0, "Percent", "Orange"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 5. bağlantı sözleşmeleri ana rapor
def baglanti_sozlesme(filters):
    p = {"etiket": BAGLANTI_ETIKET}
    kosul = ""
    if filters.get("customer"):
        kosul = " AND so.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    veri = frappe.db.sql("""
        SELECT so.name AS so, so.transaction_date, so.delivery_date, so.customer, so.customer_name,
               so.status, soi.item_code, soi.item_name, soi.qty, soi.delivered_qty,
               (soi.qty - soi.delivered_qty) AS kalan, soi.rate, soi.amount,
               soi.uom, so.project
        FROM `tabSales Order` so
        JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1 AND so._user_tags LIKE %(etiket)s
    """ + kosul + " ORDER BY so.delivery_date ASC, so.customer_name ASC, soi.idx ASC", p, as_dict=True)

    bugun = getdate(nowdate())
    rows, tbedel, tteslim = [], 0.0, 0.0
    for d in veri:
        qty = flt(d.qty)
        teslim = flt(d.delivered_qty)
        kalan = flt(d.kalan)
        oran = (teslim / qty * 100) if qty else 0
        gun = date_diff(getdate(d.delivery_date), bugun) if d.delivery_date else None
        tbedel += flt(d.amount)
        tteslim += teslim * flt(d.rate)
        if kalan <= 0:
            durum = "Tamamlandı"
        elif gun is not None and gun < 0:
            durum = "GECİKMİŞ"
        elif gun is not None and gun <= 7:
            durum = "Kritik"
        else:
            durum = "Devam Ediyor"
        rows.append({
            "so": d.so,
            "transaction_date": d.transaction_date,
            "delivery_date": d.delivery_date,
            "customer": d.customer,
            "customer_name": d.customer_name,
            "item_code": d.item_code,
            "item_name": d.item_name,
            "qty": qty,
            "teslim": teslim,
            "kalan": kalan,
            "rate": flt(d.rate, 2),
            "amount": flt(d.amount, 2),
            "oran": flt(oran, 2),
            "gun": gun,
            "durum": durum,
        })

    columns = [
        kolon("Sözleşme / Sipariş", "so", "Link", 155, options="Sales Order"),
        kolon("Sözleşme Tarihi", "transaction_date", "Date", 125),
        kolon("Termin", "delivery_date", "Date", 95),
        kolon("Müşteri Kodu", "customer", "Link", 125, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 210),
        kolon("Ürün Kodu", "item_code", "Link", 110, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 200),
        kolon("Bağlantı Miktarı", "qty", "Float", 130, precision=0, disable_total=1),
        kolon("Sevk Edilen", "teslim", "Float", 110, precision=0, disable_total=1),
        kolon("Kalan", "kalan", "Float", 90, precision=0, disable_total=1),
        kolon("Fiyat", "rate", "Currency", 110, disable_total=1),
        kolon("Bağlantı Bedeli", "amount", "Currency", 140),
        kolon("Gerçekleşme %", "oran", "Percent", 115),
        kolon("Kalan Gün", "gun", "Int", 95, disable_total=1),
        kolon("Durum", "durum", "Data", 110),
    ]
    summary = [
        ozet("Bağlantı Bedeli", flt(tbedel, 2)),
        ozet("Sevk Edilen Tutar", flt(tteslim, 2), "Currency", "Green"),
        ozet("Müşteri", len({r["customer"] for r in rows}), "Int", "Blue"),
        ozet("Gecikmiş Satır", len([r for r in rows if r["durum"] == "GECİKMİŞ"]), "Int", "Red"),
        ozet("Açık Miktar", flt(sum(r["kalan"] for r in rows)), "Float", "Orange"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 6. bağlantı kârlılık
def baglanti_karlilik(filters):
    p = {"etiket": BAGLANTI_ETIKET}
    kosul = ""
    if filters.get("customer"):
        kosul = " AND so.customer = %(musteri)s"
        p["musteri"] = filters["customer"]

    veri = frappe.db.sql("""
        SELECT so.name AS so, so.customer, so.customer_name, so.delivery_date,
               soi.item_code, soi.item_name, soi.qty, soi.delivered_qty,
               (soi.qty - soi.delivered_qty) AS kalan, soi.rate
        FROM `tabSales Order` so
        JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1 AND so._user_tags LIKE %(etiket)s
    """ + kosul + " ORDER BY so.delivery_date ASC", p, as_dict=True)

    # ürün bazında son üretim birim maliyeti
    kodlar = sorted({d.item_code for d in veri if d.item_code})
    maliyet = {}
    if kodlar:
        yer = ", ".join(["%s"] * len(kodlar))
        for r in frappe.db.sql("""
            SELECT sle.item_code, sle.valuation_rate, sle.posting_date
            FROM `tabStock Ledger Entry` sle
            JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND se.purpose IN ('Manufacture', 'Repack')
            WHERE sle.actual_qty > 0 AND sle.is_cancelled = 0 AND se.docstatus = 1
              AND sle.item_code IN (%s)
            ORDER BY sle.posting_date DESC, sle.creation DESC
        """ % yer, kodlar, as_dict=True):
            maliyet.setdefault(r.item_code, flt(r.valuation_rate))

    rows, tmarj, tpot = [], 0.0, 0.0
    for d in veri:
        fiyat = flt(d.rate)
        birim_maliyet = maliyet.get(d.item_code)
        if birim_maliyet is None:
            durum = "Maliyet Yok"
            marj = marj_yuzde = None
            potansiyel = None
        else:
            marj = fiyat - birim_maliyet
            marj_yuzde = (marj / fiyat * 100) if fiyat else 0
            potansiyel = marj * flt(d.kalan)
            durum = "Zarar" if marj < 0 else ("Düşük Marj" if marj_yuzde < 10 else "Kârlı")
            tmarj += marj * flt(d.delivered_qty)
            tpot += potansiyel or 0
        rows.append({
            "so": d.so,
            "customer": d.customer,
            "customer_name": d.customer_name,
            "delivery_date": d.delivery_date,
            "item_code": d.item_code,
            "item_name": d.item_name,
            "qty": flt(d.qty),
            "teslim": flt(d.delivered_qty),
            "kalan": flt(d.kalan),
            "fiyat": flt(fiyat, 2),
            "birim_maliyet": flt(birim_maliyet, 2) if birim_maliyet is not None else None,
            "marj": flt(marj, 2) if marj is not None else None,
            "marj_yuzde": flt(marj_yuzde, 2) if marj_yuzde is not None else None,
            "potansiyel": flt(potansiyel, 2) if potansiyel is not None else None,
            "durum": durum,
        })
    rows.sort(key=lambda r: (r["marj_yuzde"] is None, r["marj_yuzde"] or 0))

    columns = [
        kolon("Bağlantı", "so", "Link", 150, options="Sales Order"),
        kolon("Müşteri Kodu", "customer", "Link", 125, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 210),
        kolon("Termin", "delivery_date", "Date", 95),
        kolon("Ürün Kodu", "item_code", "Link", 110, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 205),
        kolon("Bağlantı Miktarı", "qty", "Float", 130, precision=0, disable_total=1),
        kolon("Sevk Edilen", "teslim", "Float", 110, precision=0, disable_total=1),
        kolon("Kalan", "kalan", "Float", 90, precision=0, disable_total=1),
        kolon("Bağlantı Fiyatı", "fiyat", "Currency", 125, disable_total=1),
        kolon("Üretim Maliyeti", "birim_maliyet", "Currency", 135, disable_total=1),
        kolon("Birim Marj", "marj", "Currency", 115, disable_total=1),
        kolon("Marj %", "marj_yuzde", "Percent", 90, disable_total=1),
        kolon("Kalan Marj Potansiyeli", "potansiyel", "Currency", 175),
        kolon("Durum", "durum", "Data", 110),
    ]
    summary = [
        ozet("Sevk Edilen Marj", flt(tmarj, 2), "Currency", "Green" if tmarj >= 0 else "Red"),
        ozet("Kalan Marj Potansiyeli", flt(tpot, 2), "Currency", "Blue"),
        ozet("Zararlı Satır", len([r for r in rows if (r["marj"] or 0) < 0]), "Int", "Red"),
        ozet("Maliyeti Olmayan", len([r for r in rows if r["birim_maliyet"] is None]), "Int", "Grey"),
        ozet("Düşük Marj", len([r for r in rows if r["durum"] == "Düşük Marj"]), "Int", "Orange"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 7. bağlantı - spot karşılaştırma
def baglanti_spot(filters):
    f, t = donem(filters, 365)
    p = {"f": f, "t": t, "etiket": BAGLANTI_ETIKET}
    veri = frappe.db.sql("""
        SELECT soi.item_code, MAX(soi.item_name) AS item_name,
               SUM(CASE WHEN so._user_tags LIKE %(etiket)s THEN soi.qty ELSE 0 END) AS baglanti_qty,
               SUM(CASE WHEN so._user_tags LIKE %(etiket)s THEN soi.amount ELSE 0 END) AS baglanti_tutar,
               SUM(CASE WHEN so._user_tags NOT LIKE %(etiket)s OR so._user_tags IS NULL THEN soi.qty ELSE 0 END) AS spot_qty,
               SUM(CASE WHEN so._user_tags NOT LIKE %(etiket)s OR so._user_tags IS NULL THEN soi.amount ELSE 0 END) AS spot_tutar
        FROM `tabSales Order` so
        JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1 AND so.transaction_date BETWEEN %(f)s AND %(t)s
        GROUP BY soi.item_code
        HAVING baglanti_qty > 0
        ORDER BY baglanti_tutar DESC
    """, p, as_dict=True)

    rows, tfark = [], 0.0
    for d in veri:
        bq = flt(d.baglanti_qty)
        bt = flt(d.baglanti_tutar)
        sq = flt(d.spot_qty)
        st = flt(d.spot_tutar)
        baglanti_fiyat = (bt / bq) if bq else 0
        spot_fiyat = (st / sq) if sq else None
        fark = (spot_fiyat - baglanti_fiyat) if spot_fiyat is not None else None
        fark_yuzde = (fark / baglanti_fiyat * 100) if (fark is not None and baglanti_fiyat) else None
        etki = fark * bq if fark is not None else 0
        tfark += etki
        rows.append({
            "item_code": d.item_code,
            "item_name": d.item_name,
            "baglanti_qty": bq,
            "baglanti_fiyat": flt(baglanti_fiyat, 2),
            "spot_qty": sq,
            "spot_fiyat": flt(spot_fiyat, 2) if spot_fiyat is not None else None,
            "fark": flt(fark, 2) if fark is not None else None,
            "fark_yuzde": flt(fark_yuzde, 2) if fark_yuzde is not None else None,
            "etki": flt(etki, 2),
            "durum": "Spot Yüksek" if (fark or 0) > 0 else ("Spot Düşük" if (fark or 0) < 0 else "Eşit"),
        })
    rows.sort(key=lambda r: r["etki"], reverse=True)

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 235),
        kolon("Bağlantı Miktarı", "baglanti_qty", "Float", 135, precision=0, disable_total=1),
        kolon("Bağlantı Fiyatı", "baglanti_fiyat", "Currency", 130, disable_total=1),
        kolon("Spot Miktarı", "spot_qty", "Float", 110, precision=0, disable_total=1),
        kolon("Spot Fiyatı", "spot_fiyat", "Currency", 120, disable_total=1),
        kolon("Fark (TL)", "fark", "Currency", 110, disable_total=1),
        kolon("Fark %", "fark_yuzde", "Percent", 90, disable_total=1),
        kolon("Fırsat Maliyeti", "etki", "Currency", 135),
        kolon("Durum", "durum", "Data", 110),
    ]
    summary = [
        ozet("Kalem", len(rows), "Int", "Blue"),
        ozet("Bağlantı Tutarı", flt(sum(r["baglanti_qty"] * r["baglanti_fiyat"] for r in rows), 2)),
        ozet("Fırsat Maliyeti", flt(tfark, 2), "Currency", "Orange"),
        ozet("Kıyaslanabilir Kalem", len([r for r in rows if r["spot_fiyat"]]), "Int", "Grey"),
    ]
    return columns, rows, None, None, summary
