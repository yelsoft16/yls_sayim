import frappe

V = ("MAT-STE-2026-00787", "MAT-STE-2026-00788")


def execute():
    print("NOW|", frappe.utils.now())

    print("== SLE (yeni fisler) ==")
    for r in frappe.db.sql("""
        SELECT name, posting_date, posting_time, voucher_no, actual_qty, incoming_rate, outgoing_rate,
               valuation_rate, stock_value, stock_value_difference, qty_after_transaction, batch_no, creation
        FROM `tabStock Ledger Entry` WHERE voucher_no IN %(v)s
        ORDER BY creation""", {"v": V}, as_dict=True):
        print("SLE|", dict(r))

    print()
    print("== STED ==")
    for r in frappe.db.sql("""
        SELECT parent, item_code, qty, basic_rate, valuation_rate, allow_zero_valuation_rate,
               serial_and_batch_bundle, use_serial_batch_fields, batch_no
        FROM `tabStock Entry Detail` WHERE parent IN %(v)s ORDER BY parent""", {"v": V}, as_dict=True):
        print("STED|", dict(r))

    print()
    print("== GL ==")
    for r in frappe.db.sql("""
        SELECT name, voucher_type, voucher_no, account, debit, credit, remarks
        FROM `tabGL Entry` WHERE voucher_no IN %(v)s ORDER BY name""", {"v": V}, as_dict=True):
        print("GL|", dict(r))

    print()
    print("== SON SLE (creation DESC) ==")
    for r in frappe.db.sql("""
        SELECT name, voucher_no, actual_qty, valuation_rate, stock_value, stock_value_difference, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code='AMB 0082'
        ORDER BY creation DESC LIMIT 6""", as_dict=True):
        print("TAIL|", dict(r))

    print()
    print("== BIN ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("BIN|", dict(r))

    print()
    print("== REPOST kuyrugu ==")
    op = frappe.db.sql("""SELECT COUNT(*) FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress')""")[0][0]
    print("open_n|", op)
    for r in frappe.db.sql("""SELECT name, status, creation FROM `tabRepost Item Valuation`
        WHERE item_code='AMB 0082' ORDER BY creation DESC LIMIT 3""", as_dict=True):
        print("RP|", dict(r))
    print("DONE|", frappe.utils.now())