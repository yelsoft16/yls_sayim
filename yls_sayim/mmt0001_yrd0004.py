import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("YRD0004_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate FROM tabBin
        WHERE item_code='YRD 0004' AND actual_qty != 0""", as_dict=True))
    print("YRD0004_ITEM|", frappe.db.get_value("Item", "YRD 0004", ["item_name", "stock_uom",
        "last_purchase_rate", "valuation_rate", "is_stock_item", "has_batch_no"], as_dict=True))
    print("SON_PI|", frappe.db.sql("""SELECT pi.name, pi.posting_date, pii.stock_qty,
        pii.base_net_amount / NULLIF(pii.stock_qty,0) birim FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='YRD 0004' AND pi.docstatus=1 ORDER BY pi.posting_date DESC LIMIT 3""", as_dict=True))
    print("ACIK_WO|", frappe.db.sql("""SELECT name, status, docstatus, qty, bom_no FROM `tabWork Order`
        WHERE production_item='MMT 0001' AND docstatus IN (0,1)
        AND status NOT IN ('Closed','Completed','Stopped','Cancelled') ORDER BY creation DESC""", as_dict=True))