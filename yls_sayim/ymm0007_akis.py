import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== MME 0013 IS EMIRLERI ==")
    for r in frappe.db.sql("""SELECT name, docstatus, qty, scrap_warehouse, wip_warehouse, fg_warehouse,
        creation FROM `tabWork Order` WHERE production_item='MME 0013' ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("WO|", dict(r))
    print("== YMM 0007 HAREKETLERI ==")
    for r in frappe.db.sql("""SELECT se.name, se.posting_date, se.docstatus, se.stock_entry_type,
        d.qty, d.s_warehouse, d.t_warehouse FROM `tabStock Entry Detail` d
        JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='YMM 0007' ORDER BY se.posting_date DESC, se.creation DESC LIMIT 12""", as_dict=True):
        print("YMM|", dict(r))
    print("YMM_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code='YMM 0007' AND actual_qty != 0""", as_dict=True))
    print("YMM_ITEM|", frappe.db.get_value("Item", "YMM 0007",
        ["item_name", "stock_uom", "has_batch_no", "is_stock_item", "disabled"], as_dict=True))
    print("DONE|", frappe.utils.now())