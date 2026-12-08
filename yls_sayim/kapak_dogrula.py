import frappe


def execute():
    print("BIN_0146|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0146' AND actual_qty!=0", as_dict=True))
    print("BIN_0113|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0113' AND actual_qty!=0", as_dict=True))
    print("ITEM_0146|", frappe.db.sql(
        "SELECT name, disabled, modified, modified_by FROM `tabItem` WHERE name='AMB 0146'", as_dict=True))
    print("BATCH_0146|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0146'", as_dict=True))
    print("BATCH_0113|", frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item='AMB 0113'", as_dict=True))
    print("BOM_0146|", frappe.db.sql(
        "SELECT parent FROM `tabBOM Item` WHERE item_code='AMB 0146'", as_dict=True))
    print("BOM_0113|", frappe.db.sql(
        "SELECT parent FROM `tabBOM Item` WHERE item_code='AMB 0113'", as_dict=True))
    sle = frappe.db.sql(
        """SELECT item_code, actual_qty, qty_after_transaction, posting_date, warehouse, valuation_rate, stock_value_difference
           FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-STE-2026-00575'
           ORDER BY creation""", as_dict=True)
    print("SLE_575|", sle)
    gl = frappe.db.sql(
        """SELECT account, debit, credit, is_cancelled FROM `tabGL Entry` WHERE voucher_no='MAT-STE-2026-00575'
           ORDER BY creation""", as_dict=True)
    print("GL_575|", gl)