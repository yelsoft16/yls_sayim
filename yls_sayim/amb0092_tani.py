import frappe

KOD = "AMB 0092"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "has_batch_no", "has_serial_no",
        "disabled", "is_stock_item", "item_group"], as_dict=True)
    print("ITEM|", dict(it) if it else "YOK")
    if not it:
        return
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, ordered_qty,
        valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s""", KOD, as_dict=True))
    print("BATCH_MEVCUT|", frappe.db.sql("SELECT name, batch_qty, disabled FROM tabBatch WHERE item=%s", KOD, as_dict=True))
    print("SLE_SAYI|", frappe.db.sql("""SELECT COUNT(*) n, MIN(posting_date) ilk, MAX(posting_date) son
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0""", KOD, as_dict=True))
    print("HAREKET_TIPI|", frappe.db.sql("""SELECT voucher_type, COUNT(*) n, SUM(actual_qty) net
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 GROUP BY voucher_type""", KOD, as_dict=True))
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Purchase Invoice", "tabPurchase Invoice Item"),
                     ("Sales Invoice", "tabSales Invoice Item"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item"),
                     ("Delivery Note", "tabDelivery Note Item")):
        for ds, et in ((0, "TASLAK"), (1, "ONAYLI")):
            rr = frappe.db.sql(f"""SELECT DISTINCT p.name, p.owner FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
                WHERE d.item_code=%s AND p.docstatus=%s ORDER BY p.creation DESC LIMIT 5""", (KOD, ds), as_dict=True)
            if rr:
                print(f"{et}_{tbl.replace(' ', '')}|", [dict(x) for x in rr])
    print("QUEUE|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())