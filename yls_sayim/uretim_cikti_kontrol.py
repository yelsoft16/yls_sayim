
import frappe

V = ["MAT-STE-2026-00749-1","MAT-STE-2026-00754","MAT-STE-2026-00863",
     "MAT-STE-2026-00864","MAT-STE-2026-00907-1","MAT-STE-2026-00923"]

def execute():
    for v in V:
        print("V|" + v)
        for r in frappe.db.sql("""
            SELECT item_code, warehouse, actual_qty, incoming_rate, valuation_rate, stock_value_difference
            FROM `tabStock Ledger Entry`
            WHERE voucher_no=%s AND actual_qty > 0 AND is_cancelled=0 AND docstatus=1
            ORDER BY actual_qty DESC
        """, (v,), as_dict=True):
            print("  OUT|%s|%s|qty=%s|in=%s|svd=%s" % (r.item_code, r.warehouse, r.actual_qty, r.incoming_rate, r.stock_value_difference))
    return "OK"
