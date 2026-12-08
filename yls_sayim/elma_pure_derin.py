# -*- coding: utf-8 -*-
"""5/1 teneke elma adayları: üretim (bayraksız dahil), stok, BOM, SLE."""
import frappe

CAND = ["MME 0007", "MME 0012", "MME 0014", "MMD 0002", "MME 0011"]


def execute():
    for it in CAND:
        print("=" * 70)
        d = frappe.db.get_value("Item", it, ["item_name", "item_group", "stock_uom", "disabled", "has_batch_no", "is_stock_item", "creation"], as_dict=True)
        print("| ITEM:", it, "|", d.item_name, "|", d.item_group, "|", d.stock_uom, "| pasif:", d.disabled, "| oluşturma:", d.creation)

        print("-- ÜRETİM (Manufacture, her satır)")
        rows = frappe.db.sql("""
            SELECT se.name, se.posting_date, se.docstatus, d.qty, d.is_finished_item, d.t_warehouse, d.valuation_rate
            FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
            WHERE se.purpose='Manufacture' AND d.item_code=%s
            ORDER BY se.posting_date DESC LIMIT 10
        """, it, as_dict=True)
        for r in rows:
            print("|", r["name"], "|", r["posting_date"], "| ds:", r["docstatus"], "| qty:", r["qty"], "| finished:", r["is_finished_item"], "|", r["t_warehouse"], "| vr:", r["valuation_rate"])
        if not rows:
            print("| üretim kaydı YOK")

        print("-- STOK (depo)")
        for b in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM tabBin WHERE item_code=%s AND actual_qty<>0", it, as_dict=True):
            print("|", b["warehouse"], "|", b["actual_qty"], "|", round(b["stock_value"], 2), "| vr:", round(b["valuation_rate"], 4))

        print("-- SON 8 SLE")
        for s in frappe.db.sql("""
            SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction,
                   incoming_rate, valuation_rate, stock_value_difference
            FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
            ORDER BY posting_date DESC, posting_time DESC, creation DESC LIMIT 8
        """, it, as_dict=True):
            print("|", s["posting_date"], s["posting_time"], "|", s["voucher_type"], "|", s["voucher_no"], "|", s["warehouse"],
                  "| qty:", s["actual_qty"], "| qat:", s["qty_after_transaction"], "| ir:", s["incoming_rate"], "| vr:", s["valuation_rate"], "| svd:", round(s["stock_value_difference"], 2))

        print("-- BOM")
        for b in frappe.db.sql("SELECT name, quantity, is_active, is_default, docstatus, total_cost, base_total_cost, raw_material_cost, operating_cost FROM tabBOM WHERE item=%s ORDER BY creation DESC", it, as_dict=True):
            print("|", b["name"], "| qty:", b["quantity"], "| aktif:", b["is_active"], "| default:", b["is_default"], "| ds:", b["docstatus"],
                  "| total:", b["total_cost"], "| base:", b["base_total_cost"], "| rm:", b["raw_material_cost"], "| op:", b["operating_cost"])
    return {}