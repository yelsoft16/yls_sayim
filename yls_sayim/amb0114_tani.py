import frappe

KOD = "AMB 0114"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "has_batch_no", "has_serial_no",
        "disabled", "is_stock_item", "item_group"], as_dict=True)
    print("ITEM|", dict(it) if it else "YOK")
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate,
        stock_value FROM tabBin WHERE item_code=%s""", KOD, as_dict=True))
    print("BATCH|", frappe.db.sql("SELECT name, batch_qty, disabled FROM tabBatch WHERE item=%s", KOD, as_dict=True))
    print("SLE|", frappe.db.sql("""SELECT posting_date, posting_time, voucher_type, voucher_no,
        warehouse, actual_qty, qty_after_transaction, incoming_rate, outgoing_rate, stock_value_difference
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date, posting_time""", KOD, as_dict=True))
    print("SABB|", frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.item_code=%s""", KOD)[0][0])
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Purchase Invoice", "tabPurchase Invoice Item"),
                     ("Sales Invoice", "tabSales Invoice Item"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item"),
                     ("Delivery Note", "tabDelivery Note Item")):
        rr = frappe.db.sql(f"""SELECT DISTINCT p.name, p.owner FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code=%s AND p.docstatus=0 LIMIT 5""", KOD, as_dict=True)
        if rr:
            print("TASLAK|", tbl, "|", [dict(x) for x in rr])
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])