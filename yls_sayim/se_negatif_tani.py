import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) WO MFG-WO-2026-00370 ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, status, production_item, qty, produced_qty, bom_no, owner,
                      creation, modified FROM `tabWork Order` WHERE name='MFG-WO-2026-00370'""",
            as_dict=True):
        print("WO|", r)

    print("== 2) Bu WO'dan oluşan SE'ler ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, purpose, stock_entry_type, owner, creation, modified
               FROM `tabStock Entry` WHERE work_order='MFG-WO-2026-00370' ORDER BY creation DESC""",
            as_dict=True):
        print("SE|", r)
        for it in frappe.db.sql(
                """SELECT idx, item_code, qty, uom, basic_rate, valuation_rate, amount,
                          s_warehouse, t_warehouse
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True):
            print("   IT|", it)

    print("== 3) Bugünkü taslak SE'ler ==")
    for r in frappe.db.sql(
            """SELECT name, purpose, owner, creation FROM `tabStock Entry`
               WHERE docstatus=0 ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("DRAFT|", r)

    print("== 4) İlgili ürünler (YMM 0019 / YMM 0012) ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, stock_uom, is_stock_item, has_batch_no FROM `tabItem`
               WHERE name LIKE 'YMM 0019%%' OR name LIKE 'YMM 0012%%'""", as_dict=True):
        print("ITEM|", r)
    for kod in ["YMM 0019", "YMM 0012"]:
        print("--", kod)
        print("   BIN|", frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s",
            kod, as_dict=True))
        for r in frappe.db.sql(
                """SELECT posting_date, voucher_type, voucher_no, actual_qty, valuation_rate,
                          stock_value_difference, warehouse FROM `tabStock Ledger Entry`
                   WHERE item_code=%s ORDER BY creation DESC LIMIT 6""", kod, as_dict=True):
            print("   SLE|", r)

    print("== 5) Negatif değerli Bin taraması ==")
    for r in frappe.db.sql(
            """SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE valuation_rate < 0 OR stock_value < 0 ORDER BY valuation_rate LIMIT 30""",
            as_dict=True):
        print("   ", r)

    print("== 6) Negatif basic_rate içeren SE satırları (son 20) ==")
    for r in frappe.db.sql(
            """SELECT parent, idx, item_code, qty, basic_rate, valuation_rate FROM `tabStock Entry Detail`
               WHERE basic_rate < 0 ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("   ", r)