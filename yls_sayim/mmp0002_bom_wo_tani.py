import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM|", frappe.db.get_value("Item", "MMP 0002", ["item_name", "stock_uom", "default_bom",
        "has_batch_no"], as_dict=True))
    print("BOMLAR|", frappe.db.sql("""SELECT name, docstatus, is_active, is_default, quantity, uom,
        rm_cost_as_per, raw_material_cost, total_cost FROM tabBOM WHERE item='MMP 0002'
        ORDER BY creation""", as_dict=True))
    for b in frappe.db.sql("""SELECT name FROM tabBOM WHERE item='MMP 0002' AND docstatus=1""", as_dict=True):
        print("== BOM:", b["name"])
        for r in frappe.db.sql("""SELECT idx, item_code, item_name, qty, uom, rate, amount
            FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""", b["name"], as_dict=True):
            print("   BOMITEM|", dict(r))
    print("YRD0013|", frappe.db.get_value("Item", "YRD 0013", ["item_name", "stock_uom", "is_stock_item",
        "has_batch_no", "last_purchase_rate", "disabled"], as_dict=True))
    print("YRD0013_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate FROM tabBin
        WHERE item_code='YRD 0013' AND actual_qty != 0""", as_dict=True))
    print("== ACIK IS EMIRLERI (MMP 0002) ==")
    for w in frappe.db.sql("""SELECT name, status, docstatus, qty, produced_qty, bom_no,
        planned_start_date, creation FROM `tabWork Order`
        WHERE production_item='MMP 0002' AND docstatus IN (0,1)
        AND status NOT IN ('Closed','Completed','Stopped','Cancelled') ORDER BY creation DESC""", as_dict=True):
        print("WO|", dict(w))
        for r in frappe.db.sql("""SELECT idx, item_code, item_name, required_qty, transferred_qty,
            consumed_qty, rate, source_warehouse FROM `tabWork Order Item`
            WHERE parent=%s ORDER BY idx""", w["name"], as_dict=True):
            print("   WOITEM|", dict(r))