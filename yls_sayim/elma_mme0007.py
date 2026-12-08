# -*- coding: utf-8 -*-
"""MME 0007 derin analiz: SLE geçmişi, reconciliation, BOM, varyantlar."""
import frappe


def execute():
    it = "MME 0007"
    print("### VARYANT / BENZER KODLAR")
    for r in frappe.db.sql("SELECT name, item_name, disabled FROM tabItem WHERE name LIKE 'MME 0007%%' OR UPPER(item_name) LIKE '%%KÜP ELMA%%'", as_dict=True):
        print("|", r["name"], "|", r["item_name"], "| pasif:", r["disabled"])

    print()
    print("### TÜM SLE (MME 0007)")
    for s in frappe.db.sql("""
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction,
               incoming_rate, valuation_rate, stock_value_difference, batch_no
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date, posting_time, creation
    """, it, as_dict=True):
        print("|", s["posting_date"], str(s["posting_time"])[:8], "|", s["voucher_type"], "|", s["voucher_no"], "|", s["warehouse"],
              "| qty:", s["actual_qty"], "| qat:", s["qty_after_transaction"], "| ir:", s["incoming_rate"],
              "| vr:", s["valuation_rate"], "| svd:", round(s["stock_value_difference"], 2), "| batch:", s["batch_no"])

    print()
    print("### RECONCILIATION MAT-RECO-2026-00144 (MME 0007)")
    for r in frappe.db.sql("""
        SELECT i.qty, i.valuation_rate, i.amount, i.current_qty, i.current_valuation_rate, i.current_amount, i.warehouse
        FROM `tabStock Reconciliation` p JOIN `tabStock Reconciliation Item` i ON i.parent=p.name
        WHERE p.name='MAT-RECO-2026-00144' AND i.item_code=%s
    """, it, as_dict=True):
        print("|", r)
    print("| RECO başlık:", frappe.db.get_value("Stock Reconciliation", "MAT-RECO-2026-00144",
                                                ["posting_date", "docstatus", "purpose", "company", "set_posting_time"], as_dict=True))

    print()
    print("### BOM-MME 0007-001 KALEMLERİ")
    b = frappe.get_doc("BOM", "BOM-MME 0007-001")
    print("| BOM:", b.name, "| qty:", b.quantity, "| rm:", b.raw_material_cost, "| op:", b.operating_cost,
          "| total:", b.total_cost, "| currency:", b.currency, "| aktif:", b.is_active, "| default:", b.is_default,
          "| with_operations:", b.with_operations, "| rm_rate_based_on:", b.rm_cost_as_per)
    tot = 0.0
    for x in b.items:
        amt = float(x.amount or 0)
        tot += amt
        vr = frappe.db.get_value("Bin", {"item_code": x.item_code}, "valuation_rate") or 0
        print("|", x.item_code, "|", x.item_name, "| qty:", x.qty, x.uom, "| rate:", x.rate, "| amount:", round(amt, 4),
              "| güncel VR:", vr)
    print("| BOM kalem toplamı:", round(tot, 4))

    print()
    print("### DİĞER 5/1 TNK MAMULLERİ (stok/üretim)")
    for r in frappe.db.sql("""
        SELECT i.name, i.item_name,
          (SELECT IFNULL(SUM(actual_qty),0) FROM tabBin b WHERE b.item_code=i.name) stok,
          (SELECT COUNT(DISTINCT se.name) FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
             WHERE se.docstatus=1 AND se.purpose='Manufacture' AND d.item_code=i.name) uretim
        FROM tabItem i
        WHERE i.item_group='MAMÜL' AND (i.item_name LIKE '%%5/1%%') ORDER BY i.name
    """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "| stok:", round(r["stok"], 2), "| üretim:", r["uretim"])
    return {}