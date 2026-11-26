# -*- coding: utf-8 -*-
"""Emrah Bey Paneli — GM dashboard KPI kartları.

Number Card tipi "Custom"; her kart bu modüldeki whitelisted bir metodu çağırır.
Kart metodu {'value': ..., 'fieldtype': 'Currency', 'options': 'TRY'} döner.
"""

import frappe
from frappe.utils import add_months, flt, getdate, nowdate


def _kart(deger, tip="Currency", birim="TRY"):
    return {"value": flt(deger, 2) if tip == "Currency" else flt(deger), "fieldtype": tip, "options": birim}


@frappe.whitelist()
def aylik_ciro():
    """Bu ayın onaylı satış faturası tutarı (KDV hariç)."""
    bugun = getdate(nowdate())
    ay_basi = bugun.replace(day=1)
    tutar = frappe.db.sql("""
        SELECT SUM(base_net_total) FROM `tabSales Invoice`
        WHERE docstatus = 1 AND posting_date BETWEEN %s AND %s
    """, (ay_basi, bugun))[0][0]
    return _kart(tutar)


@frappe.whitelist()
def acik_siparis():
    """Teslimi tamamlanmamış onaylı satış siparişlerinin kalan tutarı."""
    tutar = frappe.db.sql("""
        SELECT SUM((soi.qty - soi.delivered_qty) * soi.base_net_rate)
        FROM `tabSales Order` so JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1 AND so.status NOT IN ('Closed', 'Completed', 'Cancelled')
          AND (soi.qty - soi.delivered_qty) > 0
    """)[0][0]
    return _kart(tutar)


@frappe.whitelist()
def vadesi_gecmis_alacak():
    """Vadesi geçmiş açık satış faturası bakiyesi."""
    bugun = getdate(nowdate())
    tutar = frappe.db.sql("""
        SELECT SUM(outstanding_amount) FROM `tabSales Invoice`
        WHERE docstatus = 1 AND outstanding_amount > 0
          AND IFNULL(due_date, posting_date) < %s
    """, (bugun,))[0][0]
    return _kart(tutar)


@frappe.whitelist()
def stok_degeri():
    """Depolardaki toplam stok değeri."""
    tutar = frappe.db.sql("SELECT SUM(stock_value) FROM `tabBin`")[0][0]
    return _kart(tutar)


@frappe.whitelist()
def aylik_uretim():
    """Bu ay üretilen mamul miktarı (ADET)."""
    bugun = getdate(nowdate())
    ay_basi = bugun.replace(day=1)
    miktar = frappe.db.sql("""
        SELECT SUM(produced_qty) FROM `tabWork Order`
        WHERE docstatus = 1 AND actual_start_date IS NOT NULL
          AND DATE(actual_start_date) BETWEEN %s AND %s
    """, (ay_basi, bugun))[0][0]
    return _kart(miktar, "Float", None)


@frappe.whitelist()
def cek_portfoy():
    """Son 12 ayda alınan çek/senet toplamı."""
    bugun = getdate(nowdate())
    tutar = frappe.db.sql("""
        SELECT SUM(base_paid_amount) FROM `tabPayment Entry`
        WHERE docstatus = 1 AND payment_type = 'Receive'
          AND mode_of_payment IN ('ÇEK', 'SENET')
          AND posting_date >= %s
    """, (add_months(bugun, -12),))[0][0]
    return _kart(tutar)


KARTLAR = [
    ("GM - Aylık Ciro", "yls_sayim.gm_kpi.aylik_ciro", "Sales Invoice", "Blue"),
    ("GM - Açık Sipariş Tutarı", "yls_sayim.gm_kpi.acik_siparis", "Sales Order", "Orange"),
    ("GM - Vadesi Geçmiş Alacak", "yls_sayim.gm_kpi.vadesi_gecmis_alacak", "Sales Invoice", "Red"),
    ("GM - Stok Değeri", "yls_sayim.gm_kpi.stok_degeri", "Item", "Purple"),
    ("GM - Bu Ay Üretim (ADET)", "yls_sayim.gm_kpi.aylik_uretim", "Work Order", "Green"),
    ("GM - Çek / Senet Portföyü", "yls_sayim.gm_kpi.cek_portfoy", "Payment Entry", "Cyan"),
]


def kur(panel="Emrah Bey Paneli", admin_panel="Emrah Bey Paneli (Admin)"):
    """KPI kartlarını oluşturur ve panellerin en üstüne yerleştirir."""
    import json

    for ad, method, doctype, renk in KARTLAR:
        # Number Card otomatik isim (hash) üretiyor: kaydet, sonra istenen ada taşı.
        mevcut = frappe.db.get_value("Number Card", {"method": method}, "name")
        if mevcut:
            nc = frappe.get_doc("Number Card", mevcut)
        else:
            nc = frappe.new_doc("Number Card")
        nc.label = ad.replace("GM - ", "")
        nc.type = "Custom"
        nc.method = method
        nc.document_type = doctype
        nc.is_public = 1
        nc.color = renk
        nc.currency = "TRY"
        nc.save(ignore_permissions=True)
        if nc.name != ad:
            frappe.rename_doc("Number Card", nc.name, ad, force=True)
    frappe.db.commit()

    for p in (panel, admin_panel):
        if not frappe.db.exists("Workspace", p):
            continue
        ws = frappe.get_doc("Workspace", p)
        mevcut = {c.number_card_name for c in ws.number_cards}
        for ad, method, doctype, renk in KARTLAR:
            if ad not in mevcut:
                ws.append("number_cards", {"number_card_name": ad, "label": ad.replace("GM - ", "")})
        icerik = json.loads(ws.content or "[]")
        var_id = {b.get("id") for b in icerik}
        yeni = []
        if "gm_kpi_hdr" not in var_id:
            yeni.append({"id": "gm_kpi_hdr", "type": "header",
                         "data": {"text": "<span class=\"h4\"><b>YÖNETİM ÖZETİ · GM DASHBOARD</b></span>", "col": 12}})
        for i, (ad, method, doctype, renk) in enumerate(KARTLAR):
            sid = "gm_kpi_" + method.rsplit(".", 1)[-1]
            if sid not in var_id:
                yeni.append({"id": sid, "type": "number_card", "data": {"number_card_name": ad, "col": 4}})
        if yeni:
            ws.content = json.dumps(yeni + icerik, ensure_ascii=False)
        ws.save(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache()
    return [k[0] for k in KARTLAR]


def dogrula():
    sonuc = []
    for ad, method, doctype, renk in KARTLAR:
        try:
            deger = frappe.get_attr(method)()
            sonuc.append((ad, deger.get("value")))
        except Exception as ex:
            sonuc.append((ad, "%s: %s" % (type(ex).__name__, str(ex)[:120])))
    for ad, deger in sonuc:
        print("%-32s %s" % (ad, deger))
    return sonuc
