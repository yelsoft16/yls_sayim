import frappe


def execute():
    print("NOW|", frappe.utils.now())
    cols = [c[0] for c in frappe.db.sql("""SELECT column_name FROM information_schema.columns
        WHERE table_name='tabBOM Item'""")]
    print("BOMITEM_KOLONLAR|", cols)
    print("ITEM|", frappe.db.get_value("Item", "MMT 0001", ["item_name", "stock_uom", "default_bom",
        "has_batch_no"], as_dict=True))
    print("BOMLAR|", frappe.db.sql("""SELECT name, docstatus, is_active, is_default, quantity, uom,
        creation, modified FROM tabBOM WHERE item='MMT 0001' ORDER BY creation""", as_dict=True))
    for b in frappe.db.sql("SELECT name, is_default, is_active, docstatus FROM tabBOM WHERE item='MMT 0001'", as_dict=True):
        if b["docstatus"] == 1:
            print("== BOM SATIRLARI:", b["name"], "default:", b["is_default"], "aktif:", b["is_active"])
            for r in frappe.db.sql("SELECT * FROM `tabBOM Item` WHERE parent=%s ORDER BY idx", b["name"], as_dict=True):
                print("   BOMITEM|", {k: r.get(k) for k in ("idx", "item_code", "item_name", "qty", "uom",
                    "stock_qty", "stock_uom", "rate", "amount", "include_item_in_manufacturing")})
    print("== SITRIK KALEMLERI ==")
    for i in frappe.db.sql("""SELECT name, item_name, stock_uom, item_group, disabled
        FROM tabItem WHERE item_name LIKE '%SİTRİK%' OR item_name LIKE '%SITRIK%'
        OR item_name LIKE '%CITRIC%'""", as_dict=True):
        print("ITEM_S|", dict(i))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])