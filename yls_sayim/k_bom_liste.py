# -*- coding: utf-8 -*-
import frappe


def execute():
    rows = frappe.db.sql("""SELECT b.name, b.item, b.item_name, b.quantity, b.is_active, b.is_default
        FROM tabBOM b WHERE b.docstatus=1 AND b.is_active=1 AND b.item_name LIKE 'K%'
        ORDER BY b.item_name LIMIT 40""", as_dict=True)
    for r in rows:
        print("%-28s %-12s %-52s %s" % (r["name"], r["item"], r["item_name"][:50], r["quantity"]))
    print("toplam:", len(rows))
    return {}