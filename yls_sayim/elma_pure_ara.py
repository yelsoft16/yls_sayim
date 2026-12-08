# -*- coding: utf-8 -*-
"""Elma püre 5/1 mamul keşfi (salt okunur)."""
import frappe


def execute():
    print("### ADAY URUNLER (ELMA + PURE/PÜRE)")
    rows = frappe.db.sql("""
        SELECT name, item_name, item_group, stock_uom, disabled, has_batch_no, is_stock_item
        FROM tabItem
        WHERE (UPPER(item_name) LIKE '%%ELMA%%' AND (UPPER(item_name) LIKE '%%PURE%%' OR UPPER(item_name) LIKE '%%PÜRE%%'))
        ORDER BY item_group, name
    """, as_dict=True)
    for r in rows:
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### MAMUL GRUBUNDAKI ELMA URUNLERI")
    rows2 = frappe.db.sql("""
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM tabItem WHERE UPPER(item_name) LIKE '%%ELMA%%' AND item_group IN ('MAMUL','MAMULLER','YARI MAMUL')
        ORDER BY name
    """, as_dict=True)
    for r in rows2:
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### '5/1' GECEN URUNLER (ELMA)")
    rows3 = frappe.db.sql("""
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM tabItem WHERE UPPER(item_name) LIKE '%%ELMA%%' AND item_name LIKE '%%5/1%%'
    """, as_dict=True)
    for r in rows3:
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["disabled"])
    return {}