import frappe


def execute():
    print("ITEM|", frappe.db.get_value("Item", "AMB 0074", "has_batch_no"))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 0074'", as_dict=True))
    print("KARTLAR|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074' ORDER BY name", as_dict=True))
    print("RECOLAR|", frappe.db.sql(
        "SELECT name, docstatus FROM `tabStock Reconciliation` WHERE name LIKE 'MAT-RECO-2026-0012%' ORDER BY name",
        as_dict=True))