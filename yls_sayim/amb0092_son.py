import frappe

KOD = "AMB 0092"


def execute():
    print("NOW|", frappe.utils.now())
    print("== BUGUN SLE ==")
    for r in frappe.db.sql("""SELECT name, voucher_type, voucher_no, actual_qty, qty_after_transaction,
        incoming_rate, stock_value_difference, posting_time, owner FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND posting_date='2026-10-28' AND is_cancelled=0 ORDER BY creation""", KOD, as_dict=True):
        print("SLE|", dict(r))
    print("== BUGUN SABB ==")
    for r in frappe.db.sql("""SELECT sabb.voucher_no, sbe.batch_no, sbe.qty, sbe.is_outward
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s AND sabb.creation >= '2026-10-28' ORDER BY sabb.creation""", KOD, as_dict=True):
        print("SABB|", dict(r))
    print("SON_BIN|", frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM tabBin WHERE item_code=%s", KOD, as_dict=True))
    print("SON_BATCH|", frappe.db.sql("SELECT name, batch_qty FROM tabBatch WHERE item=%s", KOD, as_dict=True))
    print("PARTISIZ_SABB|", frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s AND (sbe.batch_no IS NULL OR sbe.batch_no='')""", KOD)[0][0])
    print("TASLAK|", frappe.db.sql("""SELECT DISTINCT p.name FROM `tabStock Entry` p JOIN `tabStock Entry Detail` d ON d.parent=p.name
        WHERE d.item_code=%s AND p.docstatus=0""", KOD, as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])