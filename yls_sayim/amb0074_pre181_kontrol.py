import frappe


def execute():
    print("PRE|", frappe.db.sql(
        """SELECT name, supplier, posting_date, docstatus, is_return, total_qty, grand_total, per_billed
           FROM `tabPurchase Receipt` WHERE name='MAT-PRE-2026-00181'""", as_dict=True))
    print("PRE_SATIR|", frappe.db.sql(
        """SELECT item_code, qty, received_qty, warehouse, batch_no, docstatus, rate, amount
           FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00181'""", as_dict=True))
    print("SLE_PRE|", frappe.db.sql(
        """SELECT voucher_type, voucher_no, item_code, actual_qty, qty_after_transaction, warehouse, batch_no, is_cancelled, creation
           FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-PRE-2026-00181'
           ORDER BY creation""", as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("SABB_TUM|", frappe.db.sql(
        """SELECT sabb.name, sabb.voucher_no vn, sabb.docstatus, sbe.batch_no, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='AMB 0074' ORDER BY sabb.creation""", as_dict=True))