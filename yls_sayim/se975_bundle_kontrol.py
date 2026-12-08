import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("DETAY_BUNDLE|", frappe.db.sql("""SELECT idx, item_code, serial_and_batch_bundle,
        use_serial_batch_fields, batch_no FROM `tabStock Entry Detail`
        WHERE parent='MAT-STE-2026-00975' ORDER BY idx""", as_dict=True))
    print("SLE_BUNDLE|", frappe.db.sql("""SELECT item_code, warehouse, actual_qty,
        serial_and_batch_bundle, is_cancelled FROM `tabStock Ledger Entry`
        WHERE voucher_no='MAT-STE-2026-00975' ORDER BY creation""", as_dict=True))
    print("SABB_DURUM|")
    for r in frappe.db.sql("""SELECT name, docstatus, item_code FROM `tabSerial and Batch Bundle`
        WHERE voucher_no='MAT-STE-2026-00975'""", as_dict=True):
        print("   SABB|", dict(r))
        for b in frappe.db.sql("""SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s""",
            r["name"], as_dict=True):
            print("      E|", dict(b))