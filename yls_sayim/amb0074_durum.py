import frappe


def execute():
    print("ITEM|", frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, has_batch_no, has_serial_no, disabled, is_stock_item FROM `tabItem` WHERE name='AMB 0074'",
        as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0074' AND actual_qty!=0",
        as_dict=True))
    sle = frappe.db.count("Stock Ledger Entry", {"item_code": "AMB 0074", "is_cancelled": 0})
    print("SLE_ADET|", sle)
    print("BOM|", frappe.db.sql(
        """SELECT bi.parent, bi.qty, bom.item finished, bom.docstatus, bom.is_active
           FROM `tabBOM Item` bi JOIN `tabBOM` bom ON bom.name=bi.parent
           WHERE bi.item_code='AMB 0074'""",
        as_dict=True))
    print("PR|", frappe.db.sql(
        "SELECT parent, qty FROM `tabPurchase Receipt Item` WHERE item_code='AMB 0074'", as_dict=True))
    print("STE|", frappe.db.sql(
        "SELECT parent, qty FROM `tabStock Entry Detail` WHERE item_code='AMB 0074'", as_dict=True))