# -*- coding: utf-8 -*-
"""GM rapor seti — satış, kârlılık, segment, trend."""

import frappe
from frappe.utils import add_days, date_diff, flt, getdate

from yls_sayim.gm_raporlar import (
    MALIYET,
    MALIYET_QTY,
    donem,
    kolon,
    maliyet_cte,
    onceki_donem,
    ozet,
    satis_sql,
)

AY_BASI = "DATE_SUB(si.posting_date, INTERVAL (DAY(si.posting_date) - 1) DAY)"
HAFTA_BASI = "DATE_SUB(si.posting_date, INTERVAL WEEKDAY(si.posting_date) DAY)"


def _donem_ifade(kirilim):
    return HAFTA_BASI if (kirilim or "").lower().startswith("hafta") else AY_BASI


def _kaydirilmis(kirilim, gun):
    return _donem_ifade(kirilim).replace("si.posting_date", "DATE_SUB(si.posting_date, INTERVAL %(kaydir)s DAY)").replace(
        "INTERVAL (DAY(DATE_SUB(si.posting_date, INTERVAL %(kaydir)s DAY)) - 1)", "INTERVAL (DAY(DATE_SUB(si.posting_date, INTERVAL %(kaydir)s DAY)) - 1)"
    )


# ------------------------------------------------------------------ 1. satış performans
def satis_performans(filters):
    f, t = donem(filters, 90)
    kirilim = filters.get("kirilim") or "Ay"
    ifade = _donem_ifade(kirilim)
    kosul, p = satis_sql(filters, f, t)

    sql = """
        SELECT %s AS donem, COUNT(DISTINCT si.name) AS fatura, COUNT(DISTINCT si.customer) AS musteri,
               SUM(sii.stock_qty) AS miktar, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE %s
        GROUP BY donem ORDER BY donem
    """ % (ifade, kosul)
    veri = frappe.db.sql(sql, p, as_dict=True)

    pf, pt = onceki_donem(f, t)
    kaydir = max(date_diff(t, pf) + 1, 1)
    ifade_prev = ifade.replace("si.posting_date", "DATE_SUB(si.posting_date, INTERVAL %(kaydir)s DAY)")
    kosul_prev, pp = satis_sql(filters, pf, pt)
    pp["kaydir"] = kaydir
    sql_prev = """
        SELECT %s AS donem, COUNT(DISTINCT si.name) AS fatura, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE %s
        GROUP BY donem ORDER BY donem
    """ % (ifade_prev, kosul_prev)
    onceki = {}
    for r in frappe.db.sql(sql_prev, pp, as_dict=True):
        onceki[getdate(add_days(getdate(r.donem), kaydir))] = r

    rows, tc, tp, tf = [], 0.0, 0.0, 0
    for d in veri:
        ciro = flt(d.ciro)
        fatura = int(d.fatura or 0)
        onceki_ciro = flt((onceki.get(getdate(d.donem)) or {}).get("ciro")) if onceki else 0.0
        degisim = ((ciro - onceki_ciro) / onceki_ciro * 100) if onceki_ciro else None
        tc += ciro
        tp += onceki_ciro
        tf += fatura
        rows.append({
            "donem": d.donem,
            "fatura": fatura,
            "musteri": int(d.musteri or 0),
            "miktar": flt(d.miktar),
            "ciro": flt(ciro, 2),
            "ort_fatura": flt(ciro / fatura, 2) if fatura else 0,
            "onceki_ciro": flt(onceki_ciro, 2),
            "degisim": flt(degisim, 2) if degisim is not None else None,
        })

    columns = [
        kolon("Dönem", "donem", "Date", 100),
        kolon("Fatura", "fatura", "Int", 75),
        kolon("Müşteri", "musteri", "Int", 80),
        kolon("Miktar (ADET)", "miktar", "Float", 115, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 140),
        kolon("Ortalama Fatura", "ort_fatura", "Currency", 125, disable_total=1),
        kolon("Önceki Dönem Ciro", "onceki_ciro", "Currency", 140),
        kolon("Değişim %", "degisim", "Percent", 95),
    ]
    degisim_t = ((tc - tp) / tp * 100) if tp else 0
    summary = [
        ozet("Dönem Cirosu", flt(tc, 2)),
        ozet("Önceki Dönem", flt(tp, 2), "Currency", "Grey"),
        ozet("Değişim", flt(degisim_t, 2), "Percent", "Green" if degisim_t >= 0 else "Red"),
        ozet("Fatura Sayısı", tf, "Int", "Blue"),
        ozet("Ortalama Fatura", flt(tc / tf, 2) if tf else 0, "Currency", "Blue"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 2. müşteri satış performans
def musteri_satis_performans(filters):
    f, t = donem(filters, 90)
    kosul, p = satis_sql(filters, f, t)
    veri = frappe.db.sql("""
        SELECT si.customer, si.customer_name, COUNT(DISTINCT si.name) AS fatura,
               SUM(sii.stock_qty) AS miktar, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE %s GROUP BY si.customer, si.customer_name
    """ % kosul, p, as_dict=True)

    pf, pt = onceki_donem(f, t)
    kosul_prev, pp = satis_sql(filters, pf, pt)
    onceki = {r.customer: flt(r.ciro) for r in frappe.db.sql("""
        SELECT si.customer, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE %s GROUP BY si.customer
    """ % kosul_prev, pp, as_dict=True)}

    toplam = sum(flt(d.ciro) for d in veri) or 1.0
    rows = []
    for d in veri:
        ciro = flt(d.ciro)
        onceki_ciro = onceki.get(d.customer, 0.0)
        miktar = flt(d.miktar)
        rows.append({
            "customer": d.customer,
            "customer_name": d.customer_name,
            "fatura": int(d.fatura or 0),
            "miktar": miktar,
            "ciro": flt(ciro, 2),
            "ort_fiyat": flt(ciro / miktar, 2) if miktar else 0,
            "onceki_ciro": flt(onceki_ciro, 2),
            "degisim": flt((ciro - onceki_ciro) / onceki_ciro * 100, 2) if onceki_ciro else None,
            "pay": flt(ciro / toplam * 100, 2),
        })
    rows.sort(key=lambda r: r["ciro"], reverse=True)

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 240),
        kolon("Fatura", "fatura", "Int", 75),
        kolon("Miktar (ADET)", "miktar", "Float", 110, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 145),
        kolon("Ort. Birim Fiyat", "ort_fiyat", "Currency", 125, disable_total=1),
        kolon("Önceki Dönem", "onceki_ciro", "Currency", 135),
        kolon("Değişim %", "degisim", "Percent", 95),
        kolon("Pay %", "pay", "Percent", 85),
    ]
    summary = [
        ozet("Ciro", flt(sum(r["ciro"] for r in rows), 2)),
        ozet("Müşteri Sayısı", len(rows), "Int", "Blue"),
        ozet("Fatura Sayısı", sum(r["fatura"] for r in rows), "Int", "Blue"),
        ozet("Büyüyen Müşteri", len([r for r in rows if (r["degisim"] or 0) > 0]), "Int", "Green"),
        ozet("Küçülen Müşteri", len([r for r in rows if (r["degisim"] or 0) < 0]), "Int", "Red"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 3. ürün / ürün grubu satış performans
def urun_satis_performans(filters):
    f, t = donem(filters, 90)
    kosul, p = satis_sql(filters, f, t)
    urun_bazli = (filters.get("kirilim") or "Ürün Grubu") == "Ürün"
    gruplama = "sii.item_code, sii.item_name, i.item_group" if urun_bazli else "i.item_group"
    alias = "sii.item_code AS kod, sii.item_name AS ad, i.item_group" if urun_bazli else "i.item_group AS kod, i.item_group AS ad, i.item_group"
    veri = frappe.db.sql("""
        SELECT %s, COUNT(DISTINCT si.name) AS fatura, SUM(sii.stock_qty) AS miktar,
               SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` i ON i.name = sii.item_code
        WHERE %s GROUP BY %s
    """ % (alias, kosul, gruplama), p, as_dict=True)

    pf, pt = onceki_donem(f, t)
    kosul_prev, pp = satis_sql(filters, pf, pt)
    alias_prev = "sii.item_code" if urun_bazli else "i.item_group"
    onceki = {r.kod: flt(r.ciro) for r in frappe.db.sql("""
        SELECT %s AS kod, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` i ON i.name = sii.item_code
        WHERE %s GROUP BY %s
    """ % (alias_prev, kosul_prev, alias_prev), pp, as_dict=True)}

    toplam = sum(flt(d.ciro) for d in veri) or 1.0
    rows = []
    for d in veri:
        ciro = flt(d.ciro)
        miktar = flt(d.miktar)
        onceki_ciro = onceki.get(d.kod, 0.0)
        rows.append({
            "kod": d.kod,
            "ad": d.ad,
            "fatura": int(d.fatura or 0),
            "miktar": miktar,
            "ciro": flt(ciro, 2),
            "ort_fiyat": flt(ciro / miktar, 2) if miktar else 0,
            "onceki_ciro": flt(onceki_ciro, 2),
            "degisim": flt((ciro - onceki_ciro) / onceki_ciro * 100, 2) if onceki_ciro else None,
            "pay": flt(ciro / toplam * 100, 2),
        })
    rows.sort(key=lambda r: r["ciro"], reverse=True)

    columns = [
        kolon("Ürün Grubu" if not urun_bazli else "Ürün Kodu", "kod", "Data", 160),
        kolon("Ad", "ad", "Data", 240),
        kolon("Fatura", "fatura", "Int", 75),
        kolon("Miktar (ADET)", "miktar", "Float", 110, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 145),
        kolon("Ort. Birim Fiyat", "ort_fiyat", "Currency", 125, disable_total=1),
        kolon("Önceki Dönem", "onceki_ciro", "Currency", 135),
        kolon("Değişim %", "degisim", "Percent", 95),
        kolon("Pay %", "pay", "Percent", 85),
    ]
    summary = [
        ozet("Ciro", flt(sum(r["ciro"] for r in rows), 2)),
        ozet("Kalem Sayısı", len(rows), "Int", "Blue"),
        ozet("Miktar", flt(sum(r["miktar"] for r in rows)), "Float", "Blue"),
        ozet("Büyüyen", len([r for r in rows if (r["degisim"] or 0) > 0]), "Int", "Green"),
        ozet("Küçülen", len([r for r in rows if (r["degisim"] or 0) < 0]), "Int", "Red"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 4/5. gerçek kârlılık
def _karlilik_verisi(filters, f, t, musteri_bazli):
    kosul, p = satis_sql(filters, f, t)
    gruplama = "si.customer, si.customer_name" if musteri_bazli else "sii.item_code, sii.item_name, i.item_group"
    veri = frappe.db.sql("""
        SELECT %s, SUM(sii.stock_qty) AS miktar, SUM(sii.base_net_amount) AS ciro,
               SUM(IFNULL(%s, 0)) AS maliyet, SUM(IFNULL(%s, 0)) AS maliyet_qty
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` i ON i.name = sii.item_code
        %s
        WHERE %s GROUP BY %s
    """ % (gruplama, MALIYET, MALIYET_QTY, maliyet_cte(), kosul, gruplama), p, as_dict=True)
    return veri


def musteri_karlilik(filters):
    f, t = donem(filters, 90)
    veri = _karlilik_verisi(filters, f, t, True)
    rows, tc, tm = [], 0.0, 0.0
    for d in veri:
        ciro = flt(d.ciro)
        maliyet = flt(d.maliyet)
        kar = ciro - maliyet
        marj = (kar / ciro * 100) if ciro else 0
        tc += ciro
        tm += maliyet
        rows.append({
            "customer": d.customer,
            "customer_name": d.customer_name,
            "miktar": flt(d.miktar),
            "ciro": flt(ciro, 2),
            "maliyet": flt(maliyet, 2),
            "kar": flt(kar, 2),
            "marj": flt(marj, 2),
            "durum": "Zarar" if kar < 0 else ("Düşük Marj" if marj < 10 else "Kârlı"),
        })
    rows.sort(key=lambda r: r["kar"], reverse=True)

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 240),
        kolon("Miktar (ADET)", "miktar", "Float", 110, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 145),
        kolon("Gerçek Maliyet", "maliyet", "Currency", 140),
        kolon("Brüt Kâr", "kar", "Currency", 140),
        kolon("Marj %", "marj", "Percent", 90),
        kolon("Durum", "durum", "Data", 110),
    ]
    kar = tc - tm
    summary = [
        ozet("Ciro", flt(tc, 2)),
        ozet("Gerçek Maliyet", flt(tm, 2), "Currency", "Grey"),
        ozet("Brüt Kâr", flt(kar, 2), "Currency", "Green" if kar >= 0 else "Red"),
        ozet("Marj", flt(kar / tc * 100, 2) if tc else 0, "Percent", "Green" if kar >= 0 else "Red"),
        ozet("Zararlı Müşteri", len([r for r in rows if r["kar"] < 0]), "Int", "Red"),
    ]
    return columns, rows, None, None, summary


def urun_karlilik(filters):
    f, t = donem(filters, 90)
    veri = _karlilik_verisi(filters, f, t, False)
    rows, tc, tm = [], 0.0, 0.0
    for d in veri:
        ciro = flt(d.ciro)
        maliyet = flt(d.maliyet)
        miktar = flt(d.miktar)
        kar = ciro - maliyet
        marj = (kar / ciro * 100) if ciro else 0
        tc += ciro
        tm += maliyet
        rows.append({
            "item_code": d.item_code,
            "item_name": d.item_name,
            "item_group": d.item_group,
            "miktar": miktar,
            "ciro": flt(ciro, 2),
            "birim_maliyet": flt(maliyet / miktar, 4) if miktar else 0,
            "maliyet": flt(maliyet, 2),
            "kar": flt(kar, 2),
            "marj": flt(marj, 2),
            "durum": "Zarar" if kar < 0 else ("Düşük Marj" if marj < 10 else "Kârlı"),
        })
    rows.sort(key=lambda r: r["kar"], reverse=True)

    columns = [
        kolon("Ürün Kodu", "item_code", "Link", 120, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 240),
        kolon("Ürün Grubu", "item_group", "Data", 130),
        kolon("Miktar (ADET)", "miktar", "Float", 110, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 140),
        kolon("Birim Maliyet", "birim_maliyet", "Currency", 120, disable_total=1),
        kolon("Gerçek Maliyet", "maliyet", "Currency", 135),
        kolon("Brüt Kâr", "kar", "Currency", 135),
        kolon("Marj %", "marj", "Percent", 90),
        kolon("Durum", "durum", "Data", 110),
    ]
    kar = tc - tm
    summary = [
        ozet("Ciro", flt(tc, 2)),
        ozet("Gerçek Maliyet", flt(tm, 2), "Currency", "Grey"),
        ozet("Brüt Kâr", flt(kar, 2), "Currency", "Green" if kar >= 0 else "Red"),
        ozet("Marj", flt(kar / tc * 100, 2) if tc else 0, "Percent", "Green" if kar >= 0 else "Red"),
        ozet("Zararlı Ürün", len([r for r in rows if r["kar"] < 0]), "Int", "Red"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 6. marj sapma
def marj_sapma(filters):
    f, t = donem(filters, 90)
    esik = flt(filters.get("esik") or 10)
    kosul, p = satis_sql(filters, f, t)
    veri = frappe.db.sql("""
        SELECT si.name AS fatura, si.posting_date, si.customer, si.customer_name,
               sii.item_code, sii.item_name, sii.stock_qty AS miktar,
               sii.base_net_rate AS satis_fiyati, sii.base_net_amount AS tutar,
               IFNULL(%s, 0) AS maliyet, IFNULL(%s, 0) AS maliyet_qty
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        JOIN `tabItem` i ON i.name = sii.item_code
        %s
        WHERE %s AND si.is_return = 0
        ORDER BY si.posting_date DESC, si.name DESC
    """ % (MALIYET, MALIYET_QTY, maliyet_cte(), kosul), p, as_dict=True)

    rows, tkayip, n_zarar = [], 0.0, 0
    for d in veri:
        mq = flt(d.maliyet_qty)
        birim_maliyet = flt(d.maliyet) / mq if mq else 0
        if not birim_maliyet:
            continue
        fiyat = flt(d.satis_fiyati)
        marj = ((fiyat - birim_maliyet) / fiyat * 100) if fiyat else -100
        if marj >= esik:
            continue
        kayip = (fiyat - birim_maliyet) * flt(d.miktar)
        tkayip += kayip
        if kayip < 0:
            n_zarar += 1
        rows.append({
            "fatura": d.fatura,
            "posting_date": d.posting_date,
            "customer_name": d.customer_name,
            "item_code": d.item_code,
            "item_name": d.item_name,
            "miktar": flt(d.miktar),
            "satis_fiyati": flt(fiyat, 2),
            "birim_maliyet": flt(birim_maliyet, 2),
            "marj": flt(marj, 2),
            "katki": flt(kayip, 2),
            "durum": "Zarar" if kayip < 0 else "Düşük Marj",
        })
    rows.sort(key=lambda r: r["marj"])

    columns = [
        kolon("Fatura", "fatura", "Link", 145, options="Sales Invoice"),
        kolon("Tarih", "posting_date", "Date", 95),
        kolon("Müşteri", "customer_name", "Data", 210),
        kolon("Ürün Kodu", "item_code", "Link", 115, options="Item"),
        kolon("Ürün Adı", "item_name", "Data", 210),
        kolon("Miktar", "miktar", "Float", 90, precision=0, disable_total=1),
        kolon("Satış Fiyatı", "satis_fiyati", "Currency", 115, disable_total=1),
        kolon("Birim Maliyet", "birim_maliyet", "Currency", 115, disable_total=1),
        kolon("Marj %", "marj", "Percent", 85, disable_total=1),
        kolon("Katkı (TL)", "katki", "Currency", 115),
        kolon("Durum", "durum", "Data", 110),
    ]
    summary = [
        ozet("Eşik Altı Satır", len(rows), "Int", "Orange"),
        ozet("Zararına Satır", n_zarar, "Int", "Red"),
        ozet("Toplam Katkı", flt(tkayip, 2), "Currency", "Red" if tkayip < 0 else "Green"),
        ozet("Eşik", esik, "Float", "Grey"),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 7. ABCD segment
def abcd_segment(filters):
    f, t = donem(filters, 365)
    kosul, p = satis_sql(filters, f, t)
    veri = frappe.db.sql("""
        SELECT si.customer, si.customer_name, COUNT(DISTINCT si.name) AS fatura,
               SUM(sii.stock_qty) AS miktar, SUM(sii.base_net_amount) AS ciro
        FROM `tabSales Invoice` si
        JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE %s GROUP BY si.customer, si.customer_name
    """ % kosul, p, as_dict=True)
    veri = sorted(veri, key=lambda d: flt(d.ciro), reverse=True)
    toplam = sum(flt(d.ciro) for d in veri) or 1.0

    rows, kum = [], 0.0
    for d in veri:
        ciro = flt(d.ciro)
        pay = ciro / toplam * 100
        kum += pay
        segment = "A" if kum <= 80 else ("B" if kum <= 95 else ("C" if kum <= 99 else "D"))
        rows.append({
            "customer": d.customer,
            "customer_name": d.customer_name,
            "fatura": int(d.fatura or 0),
            "miktar": flt(d.miktar),
            "ciro": flt(ciro, 2),
            "pay": flt(pay, 2),
            "kumulatif": flt(kum, 2),
            "segment": segment,
        })

    columns = [
        kolon("Müşteri Kodu", "customer", "Link", 130, options="Customer"),
        kolon("Müşteri", "customer_name", "Data", 240),
        kolon("Fatura", "fatura", "Int", 75),
        kolon("Miktar (ADET)", "miktar", "Float", 110, precision=0, disable_total=1),
        kolon("Ciro (KDV Hariç)", "ciro", "Currency", 145),
        kolon("Pay %", "pay", "Percent", 85),
        kolon("Kümülatif %", "kumulatif", "Percent", 105),
        kolon("Segment", "segment", "Data", 90),
    ]
    say = {}
    for r in rows:
        say[r["segment"]] = say.get(r["segment"], 0) + 1
    summary = [
        ozet("A Segmenti", say.get("A", 0), "Int", "Green"),
        ozet("B Segmenti", say.get("B", 0), "Int", "Blue"),
        ozet("C Segmenti", say.get("C", 0), "Int", "Orange"),
        ozet("D Segmenti", say.get("D", 0), "Int", "Red"),
        ozet("Toplam Ciro", flt(toplam, 2)),
    ]
    return columns, rows, None, None, summary


# ------------------------------------------------------------------ 8. dönemsel trend
def donemsel_trend(filters):
    ay = int(filters.get("ay_sayisi") or 12)
    bugun = getdate(frappe.utils.nowdate())
    baslangic = getdate(frappe.utils.add_months(bugun.replace(day=1), -(ay - 1)))
    ay_basi = "DATE_SUB(posting_date, INTERVAL (DAY(posting_date) - 1) DAY)"
    ay_basi_uretim = "DATE_SUB(DATE(actual_start_date), INTERVAL (DAY(actual_start_date) - 1) DAY)"

    def seri(sql):
        return {getdate(r.donem): r for r in frappe.db.sql(sql, {"bas": baslangic}, as_dict=True)}

    satis = seri("""SELECT %s AS donem, SUM(base_net_total) AS tutar, COUNT(*) AS adet
        FROM `tabSales Invoice` WHERE docstatus=1 AND posting_date >= %%(bas)s GROUP BY donem""" % ay_basi)
    alis = seri("""SELECT %s AS donem, SUM(base_net_total) AS tutar
        FROM `tabPurchase Invoice` WHERE docstatus=1 AND posting_date >= %%(bas)s GROUP BY donem""" % ay_basi)
    uretim = seri("""SELECT %s AS donem, SUM(produced_qty) AS miktar
        FROM `tabWork Order` WHERE docstatus=1 AND actual_start_date IS NOT NULL
          AND DATE(actual_start_date) >= %%(bas)s GROUP BY donem""" % ay_basi_uretim)
    tahsil = seri("""SELECT %s AS donem, SUM(base_received_amount) AS tutar
        FROM `tabPayment Entry` WHERE docstatus=1 AND payment_type='Receive' AND posting_date >= %%(bas)s GROUP BY donem""" % ay_basi)
    odeme = seri("""SELECT %s AS donem, SUM(base_paid_amount) AS tutar
        FROM `tabPayment Entry` WHERE docstatus=1 AND payment_type='Pay' AND posting_date >= %%(bas)s GROUP BY donem""" % ay_basi)

    rows, donemler = [], []
    d = baslangic
    while d <= bugun:
        donemler.append(d)
        d = getdate(frappe.utils.add_months(d, 1))
    for d in donemler:
        s = satis.get(d)
        a = alis.get(d)
        u = uretim.get(d)
        th = tahsil.get(d)
        od = odeme.get(d)
        rows.append({
            "donem": d,
            "satis": flt((s or {}).get("tutar"), 2),
            "fatura": int((s or {}).get("adet") or 0),
            "alis": flt((a or {}).get("tutar"), 2),
            "uretim": flt((u or {}).get("miktar")),
            "tahsilat": flt((th or {}).get("tutar"), 2),
            "odeme": flt((od or {}).get("tutar"), 2),
            "net_nakit": flt(flt((th or {}).get("tutar")) - flt((od or {}).get("tutar")), 2),
        })

    columns = [
        kolon("Dönem", "donem", "Date", 100),
        kolon("Satış (KDV Hariç)", "satis", "Currency", 145),
        kolon("Fatura", "fatura", "Int", 75),
        kolon("Alış (KDV Hariç)", "alis", "Currency", 145),
        kolon("Üretim Miktarı", "uretim", "Float", 120, precision=0, disable_total=1),
        kolon("Tahsilat", "tahsilat", "Currency", 130),
        kolon("Ödeme", "odeme", "Currency", 130),
        kolon("Net Nakit", "net_nakit", "Currency", 130),
    ]
    ts = sum(r["satis"] for r in rows)
    ta = sum(r["alis"] for r in rows)
    summary = [
        ozet("Toplam Satış", flt(ts, 2)),
        ozet("Toplam Alış", flt(ta, 2), "Currency", "Grey"),
        ozet("Toplam Tahsilat", flt(sum(r["tahsilat"] for r in rows), 2), "Currency", "Green"),
        ozet("Toplam Ödeme", flt(sum(r["odeme"] for r in rows), 2), "Currency", "Red"),
        ozet("Net Nakit", flt(sum(r["net_nakit"] for r in rows), 2), "Currency", "Blue"),
        ozet("Ortalama Aylık Satış", flt(ts / len(rows), 2) if rows else 0, "Currency", "Blue"),
    ]
    return columns, rows, None, None, summary
