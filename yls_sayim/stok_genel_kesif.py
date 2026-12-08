# -*- coding: utf-8 -*-
"""Stok raporu ön keşif: kapsam, negatifler, grup dağılımı."""
import frappe


def execute():
    print("### GENEL")
    r = frappe.db.sql("""
        SELECT COUNT(DISTINCT b.item_code) kalem, COUNT(*) satir,
               SUM(CASE WHEN b.actual_qty<>0 THEN 1 ELSE 0 END) stoklu_satir,
               SUM(CASE WHEN b.actual_qty<0 THEN 1 ELSE 0 END) negatif_satir,
               ROUND(SUM(b.stock_value),2) deger
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE i.is_stock_item=1
    """, as_dict=True)[0]
    print("|", r)

    print()
    print("### STOKLU / STOKSUZ KALEM")
    print("| stoklu kalem:", frappe.db.sql("""SELECT COUNT(*) FROM (SELECT item_code FROM tabBin WHERE actual_qty<>0 GROUP BY item_code) x""")[0][0])
    print("| stoksuz kalem:", frappe.db.sql("""SELECT COUNT(*) FROM tabItem i WHERE i.is_stock_item=1 AND i.disabled=0
        AND NOT EXISTS (SELECT 1 FROM tabBin b WHERE b.item_code=i.name AND b.actual_qty<>0)""")[0][0])
    print("| negatif satır:", frappe.db.sql("SELECT COUNT(*) FROM tabBin WHERE actual_qty<0")[0][0])

    print()
    print("### GRUP DAĞILIMI")
    for g in frappe.db.sql("""
        SELECT i.item_group, COUNT(DISTINCT b.item_code) kalem, ROUND(SUM(b.stock_value),2) deger
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE i.is_stock_item=1 AND b.actual_qty<>0
        GROUP BY i.item_group ORDER BY deger DESC
    """, as_dict=True):
        print("|", g["item_group"], "|", g["kalem"], "|", g["deger"])

    print()
    print("### NEGATİF SATIRLAR")
    for n in frappe.db.sql("""SELECT b.item_code, b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value
        FROM tabBin b WHERE b.actual_qty<0 ORDER BY b.stock_value""", as_dict=True):
        print("|", n["item_code"], "|", n["warehouse"], "|", n["actual_qty"], "|", n["valuation_rate"], "|", round(n["stock_value"], 2))

    print()
    print("### DEPOLAR (stoklu satır)")
    for w in frappe.db.sql("""SELECT warehouse, COUNT(*) satir, ROUND(SUM(stock_value),2) deger FROM tabBin
        WHERE actual_qty<>0 GROUP BY warehouse ORDER BY deger DESC""", as_dict=True):
        print("|", w["warehouse"], "|", w["satir"], "|", w["deger"])

    print()
    print("### DEĞER UYUMSUZLUĞU (stock_value != qty*valuation_rate)")
    r = frappe.db.sql("""SELECT COUNT(*) FROM tabBin WHERE ABS(stock_value - actual_qty*valuation_rate) > 0.05 AND actual_qty<>0""")[0][0]
    print("| adet:", r)
    return {}