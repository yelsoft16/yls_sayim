import frappe


def execute():
    print("NOW|", frappe.utils.now())
    for vt, vn in (("Stock Entry", "MAT-STE-2026-00791"),
                   ("Stock Reconciliation", "MAT-RECO-2026-00142"),
                   ("Stock Reconciliation", "MAT-RECO-2026-00007")):
        if frappe.db.exists(vt, vn):
            d = frappe.db.get_value(vt, vn, ["docstatus", "modified", "modified_by", "owner", "creation"], as_dict=True)
            print("DOC|", vt, vn, "->", dict(d))
        else:
            print("DOC|", vt, vn, "-> YOK (silinmis)")
    print("SLE_BY_VOUCHER|", frappe.db.sql("""SELECT voucher_no, COUNT(*) n,
        IFNULL(SUM(is_cancelled),0) ic FROM `tabStock Ledger Entry`
        WHERE voucher_no IN ('MAT-STE-2026-00791','MAT-RECO-2026-00142') GROUP BY voucher_no""", as_dict=True))
    print("== AMB 0116 TUM SLE ==")
    for r in frappe.db.sql("""SELECT voucher_type, voucher_no, actual_qty, qty_after_transaction,
        is_cancelled, creation FROM `tabStock Ledger Entry` WHERE item_code='AMB 0116' ORDER BY creation""", as_dict=True):
        print("SLE|", dict(r))
    print("== SON 90 DK STOCK ENTRY ==")
    for r in frappe.db.sql("""SELECT name, docstatus, stock_entry_type, owner, creation, modified
        FROM `tabStock Entry` WHERE creation > DATE_SUB(NOW(), INTERVAL 90 MINUTE)
        ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("SE|", dict(r))
    print("== SON 90 DK STOCK RECO ==")
    for r in frappe.db.sql("""SELECT name, docstatus, purpose, owner, creation, modified
        FROM `tabStock Reconciliation` WHERE creation > DATE_SUB(NOW(), INTERVAL 90 MINUTE)
        ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("RECO|", dict(r))
    print("== HM 00001 SON 3 SLE ==")
    for r in frappe.db.sql("""SELECT voucher_no, actual_qty, qty_after_transaction, is_cancelled, creation
        FROM `tabStock Ledger Entry` WHERE item_code='HM 00001' ORDER BY creation DESC LIMIT 3""", as_dict=True):
        print("HM|", dict(r))
    print("== AMB 0116 SON BELGELER ==")
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                      ("Stock Reconciliation", "tabStock Reconciliation Item")):
        for r in frappe.db.sql(f"""SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation
            FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code='AMB 0116' ORDER BY p.creation DESC LIMIT 8""", as_dict=True):
            print("DOC116|", tbl, "|", dict(r))
    print("QUEUE_N|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BIN|", frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0116'", as_dict=True))
    print("DONE|", frappe.utils.now())