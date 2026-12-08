# -*- coding: utf-8 -*-
"""Alış Faturaları Raporu — kalem bazlı, birim tutar sütunlu."""


def execute(filters=None):
    filters = filters or {}
    from_date = filters.get("from_date") or frappe.utils.month_start()
    to_date = filters.get("to_date") or frappe.utils.nowdate()

    kosul = ["p.docstatus = 1", "p.posting_date BETWEEN %s AND %s"]
    args = [from_date, to_date]
    if filters.get("supplier"):
        kosul.append("p.supplier = %s")
        args.append(filters.get("supplier"))
    if filters.get("company"):
        kosul.append("p.company = %s")
        args.append(filters.get("company"))
    if filters.get("item_code"):
        kosul.append("i.item_code = %s")
        args.append(filters.get("item_code"))

    kayitlar = frappe.db.sql(
        """SELECT p.name, p.posting_date, IFNULL(p.bill_no,'') AS bill_no, p.supplier,
                  p.supplier_name, p.currency, p.conversion_rate, p.base_net_total,
                  p.base_total_taxes_and_charges, p.base_grand_total, p.outstanding_amount,
                  p.status, p.is_return,
                  i.idx, i.item_code, i.item_name, i.qty, i.uom, i.base_rate, i.base_net_amount
           FROM `tabPurchase Invoice Item` i
           JOIN `tabPurchase Invoice` p ON p.name = i.parent
           WHERE """ + " AND ".join(kosul) + """
           ORDER BY p.posting_date DESC, p.name, i.idx""",
        tuple(args),
        as_dict=True,
    )

    columns = [
        {"fieldname": "posting_date", "label": "Fatura Tarihi", "fieldtype": "Date", "width": 100},
        {"fieldname": "name", "label": "Fatura No", "fieldtype": "Link",
         "options": "Purchase Invoice", "width": 160},
        {"fieldname": "bill_no", "label": "Tedarikçi Fatura No", "fieldtype": "Data", "width": 140},
        {"fieldname": "supplier_name", "label": "Tedarikçi", "fieldtype": "Data", "width": 190},
        {"fieldname": "item_code", "label": "Ürün Kodu", "fieldtype": "Link",
         "options": "Item", "width": 105},
        {"fieldname": "item_name", "label": "Ürün Adı", "fieldtype": "Data", "width": 250},
        {"fieldname": "qty", "label": "Miktar", "fieldtype": "Float", "precision": 3, "width": 90},
        {"fieldname": "uom", "label": "Birim", "fieldtype": "Data", "width": 65},
        {"fieldname": "birim_tutar", "label": "Birim Tutar (TL)", "fieldtype": "Currency",
         "options": "TRY", "precision": 4, "width": 120},
        {"fieldname": "net_tutar", "label": "Net Tutar (KDV Hariç, TL)", "fieldtype": "Currency",
         "options": "TRY", "width": 145},
        {"fieldname": "currency", "label": "PB", "fieldtype": "Data", "width": 50},
        {"fieldname": "conversion_rate", "label": "Kur", "fieldtype": "Float",
         "precision": 4, "width": 75},
    ]

    data = []
    for k in kayitlar:
        qty = float(k.qty or 0)
        net = float(k.base_net_amount or 0)
        birim = float(k.base_rate or 0)
        if not birim and qty:
            birim = net / qty
        data.append({
            "posting_date": k.posting_date,
            "name": k.name,
            "bill_no": k.bill_no,
            "supplier_name": k.supplier_name,
            "item_code": k.item_code,
            "item_name": k.item_name,
            "qty": qty,
            "uom": k.uom,
            "birim_tutar": round(birim, 4),
            "net_tutar": round(net, 2),
            "currency": k.currency,
            "conversion_rate": round(float(k.conversion_rate or 1), 4),
        })

    # fatura bazlı özet (mükerrer saymadan)
    faturalar = {}
    tedarikciler = {}
    aylik = {}
    t_net = 0.0
    t_kdv = 0.0
    t_genel = 0.0
    t_kalan = 0.0
    for k in kayitlar:
        if k.name in faturalar:
            continue
        faturalar[k.name] = 1
        t_net = t_net + float(k.base_net_total or 0)
        t_kdv = t_kdv + float(k.base_total_taxes_and_charges or 0)
        t_genel = t_genel + float(k.base_grand_total or 0)
        t_kalan = t_kalan + float(k.outstanding_amount or 0)
        tedarikciler[k.supplier] = 1
        ay = str(k.posting_date)[:7]
        aylik[ay] = round(aylik.get(ay, 0) + float(k.base_grand_total or 0), 2)

    sifir = 0
    for r in data:
        if not r["birim_tutar"]:
            sifir = sifir + 1

    summary = [
        {"label": "Fatura Sayısı", "value": len(faturalar), "datatype": "Int", "indicator": "Blue"},
        {"label": "Kalem Sayısı", "value": len(data), "datatype": "Int", "indicator": "Blue"},
        {"label": "Tedarikçi Sayısı", "value": len(tedarikciler), "datatype": "Int", "indicator": "Gray"},
        {"label": "Net Toplam (KDV Hariç)", "value": round(t_net, 2), "datatype": "Currency", "indicator": "Gray"},
        {"label": "KDV Toplamı", "value": round(t_kdv, 2), "datatype": "Currency", "indicator": "Orange"},
        {"label": "Genel Toplam", "value": round(t_genel, 2), "datatype": "Currency", "indicator": "Green"},
        {"label": "Kalan (Ödenmemiş)", "value": round(t_kalan, 2), "datatype": "Currency", "indicator": "Red"},
        {"label": "Birim Tutarı Olmayan Kalem", "value": sifir, "datatype": "Int",
         "indicator": "Red" if sifir else "Green"},
    ]

    etiketler = sorted(aylik.keys())
    chart = {
        "data": {"labels": etiketler,
                 "datasets": [{"name": "Alış (TL)", "values": [aylik[a] for a in etiketler]}]},
        "type": "bar",
        "colors": ["#2e7d32"],
    }

    message = ("<p style='padding:6px 10px;background:#eef4ff;border-left:4px solid #2e7d32;border-radius:4px;'>"
               "<b>Dönem:</b> " + str(from_date) + " – " + str(to_date) +
               " &nbsp;|&nbsp; <b>Fatura:</b> " + str(len(faturalar)) +
               " &nbsp;|&nbsp; <b>Kalem:</b> " + str(len(data)) +
               " &nbsp;|&nbsp; <b>Genel Toplam:</b> " + str(round(t_genel, 2)) + " TL"
               "</p>")

    return columns, data, message, chart, summary


data = execute(filters)