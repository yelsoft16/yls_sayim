import frappe


def execute():
    print("NOW|", frappe.utils.now())
    qs = frappe.db.sql("""SELECT name, item_code FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True)
    print("QUEUED_N|", len(qs))
    for q in qs:
        doc = frappe.get_doc("Repost Item Valuation", q.name)
        try:
            doc.repost_now()
            frappe.db.commit()
            st = frappe.db.get_value("Repost Item Valuation", q.name, "status")
            print("REPOST|", q.name, "|", q.item_code, "| ->", st)
        except Exception as e:
            frappe.db.rollback()
            print("REPOST_FAIL|", q.name, "|", repr(e)[:300])
    left = frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0]
    print("KALAN_QUEUE|", left)
    print()
    print("== AMB 0116 ONCE ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code='AMB 0116'""", as_dict=True):
        print("BIN|", dict(r))
    print("DONE|", frappe.utils.now())