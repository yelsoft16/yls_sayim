import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("YRD0013_BATCH|", frappe.db.sql("""SELECT name, batch_qty FROM tabBatch
        WHERE item='YRD 0013' ORDER BY creation DESC""", as_dict=True))
    print("YRD0013_SABB_BAKIYE|")
    for r in frappe.db.sql("""SELECT sbe.batch_no, SUM(CASE WHEN sbe.is_outward=1 THEN -sbe.qty ELSE sbe.qty END) kalan
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code='YRD 0013' AND sabb.docstatus=1 GROUP BY sbe.batch_no ORDER BY kalan DESC""", as_dict=True):
        print("   BATCH|", dict(r))
    print("YRD0013_ITEM|", frappe.db.get_value("Item", "YRD 0013", ["has_batch_no", "stock_uom",
        "valuation_rate"], as_dict=True))
    print("BASKA_BAG|", frappe.db.sql("""SELECT name, voucher_type FROM `tabStock Ledger Entry`
        WHERE voucher_no='MAT-STE-2026-00975' AND is_cancelled=0 LIMIT 2""", as_dict=True))
    print("WO_00975_LINK|", frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Entry` WHERE
        against_stock_entry='MAT-STE-2026-00975'""", as_dict=True))