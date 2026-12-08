import frappe

KOD = "AMB 0116"


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM|", frappe.db.get_value("Item", KOD, ["item_name", "has_batch_no", "disabled", "modified", "modified_by"], as_dict=True))
    for v in frappe.db.sql("""SELECT creation, owner FROM `tabVersion` WHERE ref_doctype='Item' AND docname=%s ORDER BY creation DESC LIMIT 5""", KOD, as_dict=True):
        print("VER|", dict(v))
    print("BIN|", frappe.db.sql("SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s", KOD, as_dict=True))
    print("BATCH|", frappe.db.sql("SELECT name, batch_qty, owner, creation FROM `tabBatch` WHERE item=%s", KOD, as_dict=True))
    print("SBE_N|", frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE item_code=%s", KOD)[0][0])
    print("SLE_N|", frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(is_cancelled),0) FROM `tabStock Ledger Entry` WHERE item_code=%s", KOD)[0])
    print("== SLE (son 12, iptal dahil) ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q,
        qty_after_transaction qat, is_cancelled, creation, owner FROM `tabStock Ledger Entry`
        WHERE item_code=%s ORDER BY creation DESC LIMIT 12""", KOD, as_dict=True):
        print("SLE|", dict(r))
    print("== SON 6 SAATTE BU KALEME DOKUNAN BELGELER (her docstatus) ==")
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Sales Invoice", "tabSales Invoice Item")):
        try:
            rows = frappe.db.sql(f"""SELECT DISTINCT p.name, p.docstatus, p.creation, p.owner
                FROM `{tbl}` p JOIN `{det}` d ON d.parent=p.name
                WHERE d.item_code=%s AND p.creation > DATE_SUB(NOW(), INTERVAL 6 HOUR)
                ORDER BY p.creation DESC LIMIT 20""", KOD, as_dict=True)
            for r in rows:
                print("DOC|", tbl, "|", dict(r))
        except Exception as e:
            print("ERR|", tbl, "|", repr(e)[:200])
    print("== RIV (AMB 0116) ==")
    for r in frappe.db.sql("""SELECT name, status, creation FROM `tabRepost Item Valuation`
        WHERE item_code=%s ORDER BY creation DESC LIMIT 8""", KOD, as_dict=True):
        print("RIV116|", dict(r))
    print("QUEUE_N|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())