import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("SE_896|", frappe.db.get_value("Stock Entry", "MAT-STE-2026-00896",
        ["stock_entry_type", "docstatus", "posting_date", "posting_time", "owner", "creation",
         "set_posting_time", "remarks"], as_dict=True))
    print("SLE_896|", frappe.db.sql("""SELECT posting_date, warehouse, actual_qty,
        qty_after_transaction, is_cancelled, docstatus FROM `tabStock Ledger Entry`
        WHERE voucher_no='MAT-STE-2026-00896'""", as_dict=True))
    print("SLE_RECO|", frappe.db.sql("""SELECT posting_date, voucher_no, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0009' AND voucher_type='Stock Reconciliation'""", as_dict=True))
    print("SLE_KRONO|", frappe.db.sql("""SELECT posting_date, voucher_no, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code='AMB 0009'
        AND is_cancelled=0 AND posting_date >= '2026-06-01' ORDER BY posting_date, creation""", as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])