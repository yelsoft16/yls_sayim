import frappe

KODLAR = ["YRD 0055", "YRD 0032", "YRD 0056"]


def execute():
    print("NOW|", frappe.utils.now())
    for KOD in KODLAR:
        print("=" * 60)
        it = frappe.db.get_value("Item", KOD,
            ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled", "item_group"],
            as_dict=True)
        print("ITEM|", KOD, "|", it)
        if not it:
            print("!! BULUNAMADI")
            continue
        for r in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, ordered_qty,
            valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty != 0
            ORDER BY warehouse""", KOD, as_dict=True):
            print("BIN|", dict(r))
        print("BATCH|", [dict(x) for x in frappe.db.sql(
            "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", KOD, as_dict=True)])
        sb = frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
            FROM `tabSerial and Batch Entry` sbe
            JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
            WHERE sbe.item_code=%s ORDER BY sabb.creation LIMIT 30""", KOD, as_dict=True)
        print("SABB_N|", len(sb))
        a = frappe.db.sql("""SELECT COUNT(*) n, IFNULL(SUM(actual_qty),0) q FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0""", KOD, as_dict=True)[0]
        print("SLE|", dict(a))
        for x in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, actual_qty,
            qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code=%s
            ORDER BY posting_date DESC, creation DESC LIMIT 5""", KOD, as_dict=True):
            print("  SLE_LAST|", dict(x))
        for tbl, det, col in (("Stock Entry", "tabStock Entry Detail", "stock_entry_type"),
                              ("Purchase Receipt", "tabPurchase Receipt Item", "status"),
                              ("Purchase Invoice", "tabPurchase Invoice Item", "status"),
                              ("Material Request", "tabMaterial Request Item", "status")):
            rr = frappe.db.sql(f"""SELECT DISTINCT p.name, p.docstatus, p.{col} FROM `tab{tbl}` p
                JOIN `{det}` d ON d.parent=p.name WHERE d.item_code=%s AND p.docstatus=0 LIMIT 10""",
                KOD, as_dict=True)
            if rr:
                print("DRAFT|", tbl, "|", [dict(x) for x in rr])
        for x in frappe.db.sql("""SELECT po.name, po.status, poi.qty, poi.received_qty
            FROM `tabPurchase Order` po JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
            WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')""",
            KOD, as_dict=True):
            print("OPEN_PO|", dict(x))
        for x in frappe.db.sql("""SELECT se.posting_date, se.name, sed.qty, se.stock_entry_type, se.work_order
            FROM `tabStock Entry` se JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
            WHERE sed.item_code=%s AND se.docstatus=1 ORDER BY se.posting_date DESC LIMIT 5""",
            KOD, as_dict=True):
            print("  SON_HAREKET|", dict(x))

    print("=" * 60)
    print("== SON YRD PARTI ADLARI (konvansiyon icin) ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation FROM `tabBatch`
        WHERE item LIKE 'YRD%' ORDER BY creation DESC LIMIT 15""", as_dict=True):
        print("  YB|", dict(r))
    print("DONE|", frappe.utils.now())