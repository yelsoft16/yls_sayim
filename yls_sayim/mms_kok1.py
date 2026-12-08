# -*- coding: utf-8 -*-
"""MMŞ 0001 maliyet kök neden — Adım 1: değerin konumu."""
import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    ITEM = "MMŞ 0001"
    HEDEF = 161.890591757

    print()
    print("### 1) BIN KAYITLARI (tam hassasiyet)")
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s ORDER BY warehouse",
        (ITEM,), as_dict=True):
        print("|", r["warehouse"], "| qty:", r["actual_qty"], "| value:", r["stock_value"], "| rate:", r["valuation_rate"])

    print()
    print("### 2) ITEM KARTI")
    r = frappe.db.sql("SELECT name, item_name, stock_uom, valuation_rate, valuation_method FROM `tabItem` WHERE name=%s", (ITEM,), as_dict=True)
    print("|", r)

    print()
    print("### 3) SLE'DE TAM/E YAKIN 161.890591757 OLAN SATIRLAR")
    rows = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
          AND ABS(valuation_rate - %s) < 0.0000005
        ORDER BY posting_date, posting_time, creation
        """, (ITEM, HEDEF), as_dict=True)
    print("| BULUNAN |", len(rows))
    for r in rows:
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"], r["voucher_no"], "|", r["warehouse"],
              "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"], "| in:", r["incoming_rate"], "| val:", r["valuation_rate"],
              "| svd:", r["stock_value_difference"], "| sv:", r["stock_value"], "|", r["name"])

    print()
    print("### 4) SON 25 SLE (tam hassasiyet)")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 25
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"][:14], r["voucher_no"], "|", r["warehouse"][:16],
              "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"], "| in:", r["incoming_rate"], "| val:", r["valuation_rate"],
              "| svd:", r["stock_value_difference"], "| sv:", r["stock_value"])
    return {}