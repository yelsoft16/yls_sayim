# -*- coding: utf-8 -*-
import frappe

def execute():
    # Bu ay: Ağustos 2026
    start = "2026-08-01"
    end = "2026-08-31 23:59:59"

    # 1) Bu ay toplam satış (fatura, docstatus=1)
    totals = frappe.db.sql("""
        SELECT
            COUNT(DISTINCT si.name) AS invoice_count,
            SUM(si.base_grand_total) AS grand_total,
            SUM(si.base_net_total) AS net_total
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1
          AND si.posting_date BETWEEN %(start)s AND %(end)s
    """, {"start": start, "end": end}, as_dict=True)[0]

    # 2) Ürün bazlı satış (adet + tutar), en çok satılan ilk
    items = frappe.db.sql("""
        SELECT
            sii.item_code,
            sii.item_name,
            SUM(sii.stock_qty) AS qty,
            SUM(sii.stock_qty * COALESCE(sii.base_rate, 0)) AS amount
        FROM `tabSales Invoice Item` sii
        INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE si.docstatus = 1
          AND si.posting_date BETWEEN %(start)s AND %(end)s
        GROUP BY sii.item_code, sii.item_name
        ORDER BY qty DESC
    """, {"start": start, "end": end}, as_dict=True)

    # 3) Müşteri bazlı
    customers = frappe.db.sql("""
        SELECT
            si.customer,
            si.customer_name,
            COUNT(DISTINCT si.name) AS invoice_count,
            SUM(si.base_grand_total) AS amount
        FROM `tabSales Invoice` si
        WHERE si.docstatus = 1
          AND si.posting_date BETWEEN %(start)s AND %(end)s
        GROUP BY si.customer, si.customer_name
        ORDER BY amount DESC
    """, {"start": start, "end": end}, as_dict=True)

    print("=== AY TOPLAMI ===")
    print(totals)
    print("")
    print("=== URUNLER (%d) ===" % len(items))
    for r in items:
        print("%s\t%s\t%s\t%s" % (r.item_code, r.item_name, round(r.qty, 2), round(r.amount, 2)))
    print("")
    print("=== MUSTERILER (%d) ===" % len(customers))
    for r in customers:
        print("%s\t%s\t%s\t%s" % (r.customer, r.customer_name, r.invoice_count, round(r.amount, 2)))