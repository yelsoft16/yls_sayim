import frappe


def execute():
    print("ITEM|", frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled, is_stock_item FROM `tabItem` WHERE name='HMÇ 0001'",
        as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, reserved_qty, projected_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='HMÇ 0001' AND actual_qty!=0",
        as_dict=True))
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date, reference_doctype, reference_name, expiry_date, disabled FROM `tabBatch` WHERE item='HMÇ 0001'",
        as_dict=True))
    sle = frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, qty_after_transaction, posting_date,
                  posting_time, warehouse, valuation_rate, is_cancelled, creation
           FROM `tabStock Ledger Entry`
           WHERE item_code='HMÇ 0001'
           ORDER BY posting_date, posting_time, creation""",
        as_dict=True)
    print("SLE|", len(sle))
    for s in sle:
        print("  |", s.voucher_type, "|", s.voucher_no, "|aq=", s.actual_qty, "|q_sonra=", s.qty_after_transaction,
              "|", s.posting_date, "|", s.warehouse, "|canc=", s.is_cancelled, "|", s.creation)