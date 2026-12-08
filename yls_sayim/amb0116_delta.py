import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== AMB 0116 SON SLE (10) ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q,
        qty_after_transaction qat, batch_no, is_cancelled, creation, owner FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0116' ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("SLE|", dict(r))
    print("== AMB 0116 BIN/BATCH ==")
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0116'", as_dict=True))
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0116'", as_dict=True))
    print("== 20:47'DEN SONRA AMB 0116'YA DOKUNAN BELGELER ==")
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                      ("Stock Reconciliation", "tabStock Reconciliation Item"),
                      ("Purchase Receipt", "tabPurchase Receipt Item"),
                      ("Sales Invoice", "tabSales Invoice Item")):
        rows = frappe.db.sql(f"""SELECT DISTINCT p.name, p.docstatus, p.creation, p.owner
            FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code='AMB 0116' AND p.creation > '2026-10-09 20:47:00'
            ORDER BY p.creation DESC LIMIT 10""", as_dict=True)
        for r in rows:
            print("DOC|", tbl, "|", dict(r))
    print("== SON 10 DK TUM STOCK ENTRY ==")
    for r in frappe.db.sql("""SELECT name, docstatus, stock_entry_type, owner, creation, modified
        FROM `tabStock Entry` WHERE creation > DATE_SUB(NOW(), INTERVAL 12 MINUTE)
        ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("SE|", dict(r))
    print("== SON 10 DK TUM RECO ==")
    for r in frappe.db.sql("""SELECT name, docstatus, owner, creation FROM `tabStock Reconciliation`
        WHERE creation > DATE_SUB(NOW(), INTERVAL 12 MINUTE) ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("RECO|", dict(r))
    print("QUEUE_GENEL|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())