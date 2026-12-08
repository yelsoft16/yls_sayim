# -*- coding: utf-8 -*-
"""Excel yapı kontrolü + kontrol notlu satır listesi."""
import frappe


def execute():
    from openpyxl import load_workbook
    p = "/home/frappe/furisan_guncel_stok_miktari_ve_birim_maliyet_2026-11-03.xlsx"
    wb = load_workbook(p)
    for n in wb.sheetnames:
        print("|", n, wb[n].max_row, "x", wb[n].max_column)

    print()
    print("### KONTROL NOTLU (11)")
    for r in frappe.db.sql("""
        SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value, i.stock_uom
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE i.is_stock_item=1 AND b.actual_qty<>0 AND (
            b.actual_qty<0 OR ABS(b.valuation_rate)<0.00005
            OR ABS(b.stock_value-b.actual_qty*b.valuation_rate)>0.05
            OR (i.stock_uom='ADET' AND b.valuation_rate>10000))
        ORDER BY b.stock_value DESC
    """, as_dict=True):
        print("|", r["item_code"], "|", r["item_name"][:44], "|", r["warehouse"], "|", r["actual_qty"], r["stock_uom"],
              "| vr:", round(r["valuation_rate"], 2), "| değer:", round(r["stock_value"], 2))
    return {}