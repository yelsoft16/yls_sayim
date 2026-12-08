import frappe


def execute():
    print("NOW|", frappe.utils.now())
    qs = frappe.db.sql("""SELECT name, item_code, creation FROM `tabRepost Item Valuation`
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
    print("== AMB 0082 FINAL ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("BIN|", dict(r))
    for r in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0082' ORDER BY name", as_dict=True):
        print("BATCH|", dict(r))
    last = frappe.db.sql("""SELECT name, actual_qty, qty_after_transaction, stock_value FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0082' AND is_cancelled=0 ORDER BY creation DESC LIMIT 1""", as_dict=True)
    print("SLE_LAST|", dict(last[0]) if last else None)
    print("HB|", frappe.db.get_value("Item", "AMB 0082", "has_batch_no"))
    print("DONE|", frappe.utils.now())