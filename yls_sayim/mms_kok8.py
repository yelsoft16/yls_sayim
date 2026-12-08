import frappe


def execute():
    print("### COMPANY VALUATION METHOD")
    for r in frappe.db.sql("SELECT name, valuation_method FROM `tabCompany`", as_dict=True):
        print("|", r["name"], "| method:", repr(r["valuation_method"]))

    print()
    print("### ITEM VALUATION METHOD DAĞILIMI")
    for r in frappe.db.sql(
        "SELECT IFNULL(NULLIF(valuation_method,''),'(boş)') m, COUNT(*) n FROM `tabItem` GROUP BY m ORDER BY n DESC", as_dict=True):
        print("|", r["m"], "|", r["n"])

    print()
    print("### SLE 07789")
    for r in frappe.db.sql(
        "SELECT name, actual_qty, qty_after_transaction, valuation_rate, stock_value_difference, stock_value, stock_uom FROM `tabStock Ledger Entry` WHERE name='MAT-SLE-2026-07789'",
        as_dict=True):
        print("|", r)

    print()
    print("### 00437 / 00473 HEADER + SATIRLAR")
    for r in frappe.db.sql(
        "SELECT name, purpose, stock_entry_type, posting_date, posting_time, docstatus FROM `tabStock Entry` WHERE name IN ('MAT-STE-2026-00437','MAT-STE-2026-00473')",
        as_dict=True):
        print("| HEADER |", r)
    for r in frappe.db.sql(
        "SELECT parent, item_code, qty, s_warehouse, t_warehouse, basic_rate, basic_amount, valuation_rate FROM `tabStock Entry Detail` WHERE parent IN ('MAT-STE-2026-00437','MAT-STE-2026-00473') ORDER BY parent, idx",
        as_dict=True):
        print("|", r)

    print()
    print("### BÜYÜK ÇIKIŞ BELGELERİ")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, voucher_type, voucher_no, actual_qty, stock_value_difference, valuation_rate
        FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0001' AND is_cancelled=0 AND docstatus=1
          AND stock_value_difference < -500000
        ORDER BY posting_date
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| qty:", r["actual_qty"],
              "| svd:", f"{float(r['stock_value_difference']):,.2f}", "| val:", f"{float(r['valuation_rate']):,.6f}")

    print()
    print("### 'ÇIKIŞ' BELGELERİNİN TÜRLERİ")
    for r in frappe.db.sql(
        """
        SELECT voucher_type, COUNT(*) n, SUM(actual_qty) q FROM `tabStock Ledger Entry`
        WHERE item_code='MMŞ 0001' AND is_cancelled=0 AND docstatus=1 GROUP BY voucher_type
        """, as_dict=True):
        print("|", r["voucher_type"], "| satır:", r["n"], "| qty:", r["q"])
    return {}