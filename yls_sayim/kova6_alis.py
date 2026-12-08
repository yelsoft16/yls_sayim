# -*- coding: utf-8 -*-
import frappe


def execute():
    for code in ("AMB 0082", "AMB 0082-1"):
        print("==", code)
        for r in frappe.db.sql("""
            SELECT p.name inv, p.posting_date, p.supplier, p.supplier_name, p.currency, p.conversion_rate,
                   i.qty, i.uom, i.rate, i.amount, p.docstatus, i.idx
            FROM `tabPurchase Invoice Item` i JOIN `tabPurchase Invoice` p ON p.name=i.parent
            WHERE i.item_code=%s AND p.docstatus=1
            ORDER BY p.posting_date DESC, p.name DESC LIMIT 5""", code, as_dict=True):
            print("  ", r["posting_date"], r["inv"], r["supplier_name"], r["qty"], r["uom"],
                  "rate:", r["rate"], "tutar:", r["amount"])
    return {}