# -*- coding: utf-8 -*-
"""Kontrol notlu satırlar + HMDV 0002 incelemesi."""
import frappe


def execute():
    print("### KONTROL NOTLU SATIRLAR (stoklu)")
    for r in frappe.db.sql("""
        SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value,
               i.stock_uom
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE b.actual_qty<>0 AND (
            b.actual_qty<0 OR ABS(b.valuation_rate)<0.00005 OR ABS(b.stock_value-b.actual_qty*b.valuation_rate)>0.05)
        ORDER BY b.stock_value DESC
    """, as_dict=True):
        print("|", r["item_code"], "|", r["item_name"][:46], "|", r["warehouse"], "|", r["actual_qty"], r["stock_uom"],
              "| vr:", r["valuation_rate"], "| değer:", round(r["stock_value"], 2))

    print()
    print("### HMDV 0002 İNCELEME")
    it = "HMDV 0002"
    print("| item:", frappe.db.get_value("Item", it, ["item_name", "item_group", "stock_uom", "has_batch_no", "is_stock_item", "disabled"], as_dict=True))
    for b in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM tabBin WHERE item_code=%s", it, as_dict=True):
        print("| bin:", b)
    print("| son 6 SLE:")
    for s in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction,
                                     incoming_rate, valuation_rate, stock_value_difference
                              FROM tabStockLedgerEntry` WHERE item_code=%s ORDER BY posting_date DESC, creation DESC LIMIT 6""".replace("tabStockLedgerEntry`", "`tabStock Ledger Entry`"), it, as_dict=True):
        print("|  ", s["posting_date"], s["voucher_type"], s["voucher_no"], s["warehouse"], s["actual_qty"],
              "| qat:", s["qty_after_transaction"], "| ir:", s["incoming_rate"], "| vr:", s["valuation_rate"], "| svd:", round(s["stock_value_difference"], 2))
    print("| PI:", frappe.db.sql("""SELECT p.name, p.posting_date, i.rate, i.qty, i.uom FROM `tabPurchase Invoice` p
        JOIN `tabPurchase Invoice Item` i ON i.parent=p.name WHERE i.item_code=%s AND p.docstatus=1
        ORDER BY p.posting_date DESC LIMIT 3""", it, as_dict=True))

    print()
    print("### PASİF + STOKLU KALEMLER")
    for r in frappe.db.sql("""SELECT i.name, i.item_name, i.disabled, ROUND(SUM(b.stock_value),2) deger
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code WHERE i.disabled=1 AND b.actual_qty<>0
        GROUP BY i.name ORDER BY deger DESC""", as_dict=True):
        print("|", r["name"], "|", r["item_name"][:46], "|", r["deger"])
    return {}