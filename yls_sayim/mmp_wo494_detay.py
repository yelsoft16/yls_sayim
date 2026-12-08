import frappe


def execute():
    print("NOW|", frappe.utils.now())
    w = frappe.db.get_value("Work Order", "MFG-WO-2026-00494", ["status", "docstatus", "qty",
        "produced_qty", "bom_no", "planned_start_date", "actual_start_date", "actual_end_date",
        "fg_warehouse", "source_warehouse", "wip_warehouse"], as_dict=True)
    print("WO|", dict(w))
    for r in frappe.db.sql("""SELECT idx, item_code, item_name, required_qty, transferred_qty,
        consumed_qty, rate, source_warehouse FROM `tabWork Order Item`
        WHERE parent='MFG-WO-2026-00494' ORDER BY idx""", as_dict=True):
        print("WOITEM|", dict(r))
    print("== WO'YA BAGLI STOCK ENTRY ==")
    for r in frappe.db.sql("""SELECT name, stock_entry_type, docstatus, posting_date, creation
        FROM `tabStock Entry` WHERE work_order='MFG-WO-2026-00494' ORDER BY creation""", as_dict=True):
        print("SE|", dict(r))
    print("== YRD 0013 SON HAREKETLER ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code='YRD 0013'
        AND is_cancelled=0 ORDER BY posting_date DESC, creation DESC LIMIT 8""", as_dict=True):
        print("SLE|", dict(r))