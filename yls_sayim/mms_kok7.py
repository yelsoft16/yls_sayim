import frappe


def execute():
    print("### COMPANY KOLONLARI (valuation)")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabCompany' AND LOWER(column_name) LIKE '%%valu%%'",
        as_dict=True):
        print("|", r["column_name"])
    print("### STOCK SETTINGS KOLONLARI (valuation)")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabStock Settings' AND LOWER(column_name) LIKE '%%valu%%'",
        as_dict=True):
        print("|", r["column_name"])
    print("### ITEM KOLONLARI (valuation)")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabItem' AND LOWER(column_name) LIKE '%%valu%%'",
        as_dict=True):
        print("|", r["column_name"])

    print()
    print("### ITEM DEĞERLERİ")
    for r in frappe.db.sql(
        "SELECT name, valuation_method, valuation_rate FROM `tabItem` WHERE name IN ('MMŞ 0001','MMV 0001-1','MMA 0001-1')", as_dict=True):
        print("|", r["name"], "| method:", repr(r["valuation_method"]), "| rate:", r["valuation_rate"])

    print()
    print("### DN 00627 ITEM")
    for r in frappe.db.sql(
        "SELECT item_code, qty, uom, conversion_factor, stock_qty, valuation_rate, batch_no, warehouse FROM `tabDelivery Note Item` WHERE parent='MAT-DN-2026-00627'",
        as_dict=True):
        print("|", r)

    print()
    print("### SLE 07789")
    for r in frappe.db.sql(
        "SELECT name, actual_qty, qty_after_transaction, valuation_rate, stock_value_difference, stock_value FROM `tabStock Ledger Entry` WHERE name='MAT-SLE-2026-07789'",
        as_dict=True):
        print("|", r)

    print()
    print("### 00437 / 00473 HEADER")
    for r in frappe.db.sql(
        "SELECT name, purpose, stock_entry_type, posting_date, posting_time, docstatus, from_warehouse, to_warehouse FROM `tabStock Entry` WHERE name IN ('MAT-STE-2026-00437','MAT-STE-2026-00473')",
        as_dict=True):
        print("|", r)
    print("### SATIRLAR")
    for r in frappe.db.sql(
        "SELECT parent, item_code, qty, s_warehouse, t_warehouse, basic_rate, basic_amount, valuation_rate FROM `tabStock Entry Detail` WHERE parent IN ('MAT-STE-2026-00437','MAT-STE-2026-00473') ORDER BY parent, idx",
        as_dict=True):
        print("|", r)

    print()
    print("### BÜYÜK ÇIKIŞLAR HANGİ BELGEDE?")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, voucher_type, voucher_no, actual_qty, stock_value_difference
        FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0001' AND is_cancelled=0 AND docstatus=1
          AND (ABS(stock_value_difference + 8035358.165) < 1 OR ABS(stock_value_difference + 3059655.22) < 1 OR ABS(stock_value_difference + 752310.40) < 1)
        """, as_dict=True):
        print("|", r)
    return {}