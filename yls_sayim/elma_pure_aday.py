# -*- coding: utf-8 -*-
"""Aday mamullerin üretim/stok istatistiği."""
import frappe

CAND = ["MMD 0002", "MME 0007", "MME 0011", "MME 0012", "MME 0014", "MME 0001", "MME 0003", "MME 0013", "MME 0006", "MML 0006"]


def execute():
    print("### PÜRELİ / DOLGU TÜM MAMULLER")
    for r in frappe.db.sql("""
        SELECT name, item_name, item_group, stock_uom FROM tabItem
        WHERE item_group='MAMÜL' AND (UPPER(item_name) LIKE '%%PÜRELİ%%' OR UPPER(item_name) LIKE '%%PURELİ%%')
        ORDER BY name
    """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["stock_uom"])

    print()
    print("### ADAYLAR: ÜRETİM + STOK")
    for it in CAND:
        if not frappe.db.exists("Item", it):
            continue
        n = frappe.db.sql("""
            SELECT COUNT(DISTINCT se.name) FROM `tabStock Entry` se
            JOIN `tabStock Entry Detail` d ON d.parent=se.name
            WHERE se.docstatus=1 AND se.purpose='Manufacture' AND d.item_code=%s AND d.is_finished_item=1
        """, it)[0][0]
        last = frappe.db.sql("""
            SELECT se.name, se.posting_date, d.qty, d.valuation_rate
            FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
            WHERE se.docstatus=1 AND se.purpose='Manufacture' AND d.item_code=%s AND d.is_finished_item=1
            ORDER BY se.posting_date DESC, se.creation DESC LIMIT 1
        """, it, as_dict=True)
        stock = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0), IFNULL(SUM(stock_value),0) FROM tabBin WHERE item_code=%s", it)[0]
        print("|", it, "| üretim:", n, "| son:", last[0] if last else None, "| stok:", round(stock[0], 3), "/", round(stock[1], 2))
    return {}