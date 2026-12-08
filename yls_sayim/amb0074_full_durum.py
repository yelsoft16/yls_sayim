import frappe


def execute():
    print("=1= ITEM|", frappe.db.get_value("Item", "AMB 0074", "has_batch_no"))
    print("=2= BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("=3= KARTLAR|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))
    print("=4= STE|", frappe.db.sql(
        """SELECT name, stock_entry_type, purpose, docstatus, posting_date
           FROM `tabStock Entry`
           WHERE name IN ('MAT-STE-2026-00635','MAT-STE-2026-00636','MAT-STE-2026-00657','MAT-STE-2026-00658')
           ORDER BY name""", as_dict=True))
    print("=5= SLE_AMB|", frappe.db.sql(
        """SELECT voucher_no, actual_qty, qty_after_transaction, warehouse, is_cancelled
           FROM `tabStock Ledger Entry` WHERE item_code='AMB 0074' AND is_cancelled=0
           ORDER BY posting_date, creation""", as_dict=True))
    print("=6= SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse, sabb.docstatus
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='AMB 0074' ORDER BY sabb.creation""", as_dict=True))