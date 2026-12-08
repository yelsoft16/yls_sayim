# -*- coding: utf-8 -*-
"""HME 0002 ELMA PÜRE (Bidon) maliyet sorgusu."""
import frappe


def execute():
    for it in ("HME 0002", "YMM 0007"):
        print("=" * 60)
        d = frappe.db.get_value("Item", it, ["item_name", "item_group", "stock_uom", "disabled", "has_batch_no"], as_dict=True)
        print("| ITEM:", it, "|", d.item_name, "|", d.item_group, "|", d.stock_uom)
        for b in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM tabBin WHERE item_code=%s AND actual_qty<>0", it, as_dict=True):
            print("| BIN |", b["warehouse"], "|", b["actual_qty"], "|", round(b["stock_value"], 2), "| VR:", round(b["valuation_rate"], 4))

        print("-- son üretim")
        for s in frappe.db.sql("""
            SELECT se.name, se.posting_date, d.qty, d.valuation_rate, d.amount, d.t_warehouse
            FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
            WHERE se.docstatus=1 AND se.purpose='Manufacture' AND d.item_code=%s AND d.is_finished_item=1
            ORDER BY se.posting_date DESC, se.creation DESC LIMIT 3
        """, it, as_dict=True):
            print("|", s["name"], "|", s["posting_date"], "| qty:", s["qty"], "| vr:", s["valuation_rate"], "| amount:", s["amount"], "|", s["t_warehouse"])

        print("-- son 5 SLE")
        for s in frappe.db.sql("""
            SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction, incoming_rate, valuation_rate, stock_value_difference
            FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
            ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 5
        """, it, as_dict=True):
            print("|", s["posting_date"], "|", s["voucher_type"], s["voucher_no"], "| qty:", s["actual_qty"], "| qat:", s["qty_after_transaction"],
                  "| ir:", s["incoming_rate"], "| vr:", s["valuation_rate"], "| svd:", round(s["stock_value_difference"], 2))

        print("-- BOM")
        for b in frappe.db.sql("SELECT name, quantity, is_active, is_default, total_cost, raw_material_cost, operating_cost FROM tabBOM WHERE item=%s AND docstatus=1", it, as_dict=True):
            print("|", b["name"], "| qty:", b["quantity"], "| total:", b["total_cost"], "| rm:", b["raw_material_cost"], "| op:", b["operating_cost"])
    return {}