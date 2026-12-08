# -*- coding: utf-8 -*-
"""MMŞ 0001 — Adım 3b: üretim maliyetleri, ambalaj rate, repost."""
import frappe


def execute():
    ITEM = "MMŞ 0001"

    print("### SON 12 ÜRETİM")
    ses = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, se.total_incoming_value, se.total_outgoing_value,
               sed.qty mamul_qty, sed.amount mamul_amount, sed.valuation_rate mamul_rate, sed.t_warehouse hedef
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date DESC, se.posting_time DESC LIMIT 12
        """, (ITEM,), as_dict=True)
    for r in ses:
        uc = (float(r["mamul_amount"] or 0) / float(r["mamul_qty"] or 1))
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["name"], "| WO:", r["work_order"],
              "| qty:", r["mamul_qty"], "| mamul amt:", f"{float(r['mamul_amount'] or 0):,.2f}", "| rate:", f"{float(r['mamul_rate'] or 0):,.4f}",
              "| in:", f"{float(r['total_incoming_value'] or 0):,.2f}", "| out:", f"{float(r['total_outgoing_value'] or 0):,.2f}",
              "| birim:", f"{uc:,.4f}")

    print()
    print("### SON ÜRETİMİN SATIRLARI (MAT-STE-2026-00457)")
    for r in frappe.db.sql(
        """
        SELECT item_code, item_name, qty, uom, s_warehouse, t_warehouse, basic_rate, basic_amount, amount, valuation_rate
        FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00457' ORDER BY idx
        """, as_dict=True):
        print("|", r["item_code"], "|", (r["item_name"] or "")[:34], "| qty:", r["qty"], r["uom"],
              "| basic_rate:", r["basic_rate"], "| basic_amount:", r["basic_amount"], "| amount:", r["amount"],
              "| val:", r["valuation_rate"], "| s:", (r["s_warehouse"] or "-")[:14], "| t:", (r["t_warehouse"] or "-")[:14])

    print()
    print("### AMBALAJ KARTLARI — GÜNCEL BIN")
    for code in ("AMB 0020", "AMB 00020", "AMB 0075", "AMB 00075", "AMB 0017", "AMB 00017", "AMB 0136", "AMB 00123"):
        rr = frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s", (code,), as_dict=True)
        it = frappe.db.sql("SELECT item_name, disabled FROM `tabItem` WHERE name=%s", (code,), as_dict=True)
        if not it:
            continue
        print("---", code, "|", it[0]["item_name"], "| pasif:", it[0]["disabled"])
        for r in rr:
            print("|   ", r["warehouse"][:22], "| qty:", r["actual_qty"], "| value:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### SON 3 ÜRETİMDE AMBALAJ SATIRLARI")
    for x in ses[:3]:
        print("---", x["name"])
        for r in frappe.db.sql(
            """
            SELECT item_code, item_name, qty, uom, basic_rate, basic_amount
            FROM `tabStock Entry Detail` WHERE parent=%s AND IFNULL(s_warehouse,'')!='' ORDER BY idx
            """, (x["name"],), as_dict=True):
            print(f"|   {r['item_code']} | {(r['item_name'] or '')[:30]} | {r['qty']} {r['uom']} | rate: {r['basic_rate']} | amt: {r['basic_amount']}")

    print()
    print("### REPOST ITEM VALUATION (MMŞ 0001)")
    rows = frappe.db.sql(
        """
        SELECT name, creation, docstatus, status, item_code, warehouse, voucher_type, voucher_no, posting_date,
               current_index, total_reposting_count, error_log, recalculate_valuation_rate
        FROM `tabRepost Item Valuation` WHERE item_code=%s ORDER BY creation DESC LIMIT 20
        """, (ITEM,), as_dict=True)
    print("| KAYIT |", len(rows))
    for r in rows:
        print("|", r["creation"], "| ds:", r["docstatus"], "|", r["status"], "|", r["voucher_type"], r["voucher_no"],
              "| idx:", r["current_index"], "/", r["total_reposting_count"], "| recalc:", r["recalculate_valuation_rate"],
              "| err:", (r["error_log"] or "-")[:40])

    print()
    print("### TÜM REPOSTLAR (son 10, item fark etmez)")
    for r in frappe.db.sql(
        "SELECT name, creation, docstatus, status, item_code, voucher_type, voucher_no, posting_date FROM `tabRepost Item Valuation` ORDER BY creation DESC LIMIT 10",
        as_dict=True):
        print("|", r["creation"], "| ds:", r["docstatus"], "|", r["status"], "|", r["item_code"], "|", r["voucher_type"], r["voucher_no"], "|", r["posting_date"])
    return {}