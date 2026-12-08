import frappe


def execute():
    print("ITEM|", frappe.db.get_value("Item", "AMB 0074", "has_batch_no"))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("KARTLAR|", frappe.db.sql(
        "SELECT name, batch_qty, reference_doctype, reference_name FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))
    print("SLE|", frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
           FROM `tabStock Ledger Entry`
           WHERE voucher_no IN ('MAT-STE-2026-00657','MAT-STE-2026-00658')
           ORDER BY creation""", as_dict=True))
    print("GL|", frappe.db.sql(
        """SELECT voucher_no, account, debit, credit FROM `tabGL Entry`
           WHERE voucher_no IN ('MAT-STE-2026-00657','MAT-STE-2026-00658') AND is_cancelled=0""", as_dict=True))
    print("SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse, sabb.docstatus
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='AMB 0074' AND sabb.docstatus=1
           ORDER BY sabb.creation""", as_dict=True))