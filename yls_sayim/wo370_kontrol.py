import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print()
    print("== WO MFG-WO-2026-00370 güncel ==")
    for r in frappe.db.sql(
            """SELECT name, status, docstatus, qty, produced_qty, modified, modified_by
               FROM `tabWork Order` WHERE name='MFG-WO-2026-00370'""", as_dict=True):
        print("   ", r)

    print()
    print("== Bu WO'nun Stock Entry'leri (tüm durumlar) ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, purpose, stock_entry_type, owner, creation, modified
               FROM `tabStock Entry` WHERE work_order='MFG-WO-2026-00370' ORDER BY creation""",
            as_dict=True):
        print("   SE|", r)
        for it in frappe.db.sql(
                """SELECT idx, item_code, qty, basic_rate, amount, s_warehouse, t_warehouse
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True):
            print("      IT|", it)

    print()
    print("== Dün gece 20:00'den beri tüm yeni SE'ler ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, purpose, work_order, owner, creation
               FROM `tabStock Entry` WHERE creation >= '2026-10-01 20:00:00' ORDER BY creation""",
            as_dict=True):
        print("   ", r)

    print()
    print("== YMM 0019 stok güncel ==")
    print("   BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YMM 0019' AND (actual_qty != 0 OR stock_value != 0)""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, valuation_rate, warehouse, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0019' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 6""", as_dict=True):
        print("   SLE|", r)

    print()
    print("== YMŞ K1 / K4 stok güncel ==")
    for kod in ["YMŞ K1", "YMŞ K4"]:
        print("   ", kod, "|", frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True))