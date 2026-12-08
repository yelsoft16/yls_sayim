import frappe


def execute():
    print("### BIN DURUMU")
    for r in frappe.db.sql(
        "SELECT item_code, warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code IN ('MMV 0001-1','MMŞ 0001') ORDER BY item_code, warehouse", as_dict=True):
        print("|", r["item_code"], "|", r["warehouse"][:26], "| qty:", r["actual_qty"], "| value:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### MMV 0001-1 SON 20 SLE (değer zinciri)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction,
               valuation_rate, stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code='MMV 0001-1' AND is_cancelled=0 AND docstatus=1
          AND posting_date >= '2026-10-10'
        ORDER BY posting_date, posting_time, creation
        """, as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"][:16], r["voucher_no"],
              "| act:", f"{float(r['actual_qty'] or 0):,.1f}", "| qat:", f"{float(r['qty_after_transaction'] or 0):,.1f}",
              "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}", "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}",
              "| sv:", f"{float(r['stock_value'] or 0):,.2f}")

    print()
    print("### RIV KAYITLARI (son 30 gün)")
    for r in frappe.db.sql(
        """
        SELECT name, creation, status, start_date, end_date FROM `tabRepost Item Valuation`
        WHERE creation >= DATE_SUB(NOW(), INTERVAL 30 DAY) ORDER BY creation DESC LIMIT 10
        """, as_dict=True):
        print("|", r["name"], "|", r["creation"], "|", r["status"], "|", r["start_date"], "->", r["end_date"])
    return {}