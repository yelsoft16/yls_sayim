# -*- coding: utf-8 -*-
"""Tüm Satışlar Raporu — Script Report (sandbox ortamında çalışır; frappe otomatik sağlanır)."""


def execute(filters=None):
    filters = filters or {}
    values = {}
    cond = ""

    if filters.get("from_date"):
        cond += " AND si.posting_date >= %(from_date)s"
        values["from_date"] = filters["from_date"]
    if filters.get("to_date"):
        cond += " AND si.posting_date <= %(to_date)s"
        values["to_date"] = filters["to_date"]
    if filters.get("customer"):
        cond += " AND si.customer = %(customer)s"
        values["customer"] = filters["customer"]
    if filters.get("item_code"):
        cond += " AND sii.item_code = %(item_code)s"
        values["item_code"] = filters["item_code"]

    rows = frappe.db.sql(
        """
        SELECT si.posting_date, si.name AS invoice, si.customer, si.customer_name,
               sii.item_code, sii.item_name, sii.qty, sii.uom,
               sii.stock_qty, sii.stock_uom,
               sii.net_rate, sii.net_amount, si.currency,
               si.is_return, sii.warehouse
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE si.docstatus = 1
        """ + cond + """
        ORDER BY si.posting_date DESC, si.name DESC, sii.idx ASC
        """,
        values,
        as_dict=True,
    )

    columns = [
        {"label": "Tarih", "fieldname": "posting_date", "fieldtype": "Date", "width": 100},
        {"label": "Fatura No", "fieldname": "invoice", "fieldtype": "Link", "options": "Sales Invoice", "width": 155},
        {"label": "Müşteri Kodu", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 130},
        {"label": "Müşteri Adı", "fieldname": "customer_name", "fieldtype": "Data", "width": 230},
        {"label": "Ürün Kodu", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 140},
        {"label": "Ürün Adı", "fieldname": "item_name", "fieldtype": "Data", "width": 250},
        {"label": "Miktar", "fieldname": "qty", "fieldtype": "Float", "precision": 3, "width": 100, "disable_total": 1},
        {"label": "Birim", "fieldname": "uom", "fieldtype": "Link", "options": "UOM", "width": 75},
        {"label": "Stok Miktarı", "fieldname": "stock_qty", "fieldtype": "Float", "precision": 3, "width": 110, "disable_total": 1},
        {"label": "Stok Birimi", "fieldname": "stock_uom", "fieldtype": "Link", "options": "UOM", "width": 95},
        {"label": "Birim Fiyat (KDV Hariç)", "fieldname": "net_rate", "fieldtype": "Currency", "options": "currency", "width": 150, "disable_total": 1},
        {"label": "Tutar (KDV Hariç)", "fieldname": "net_amount", "fieldtype": "Currency", "options": "currency", "width": 140},
        {"label": "Para Birimi", "fieldname": "currency", "fieldtype": "Link", "options": "Currency", "width": 95},
        {"label": "Depo", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 150},
        {"label": "İade", "fieldname": "is_return", "fieldtype": "Check", "width": 65},
    ]
    return columns, rows


data = execute(filters)
