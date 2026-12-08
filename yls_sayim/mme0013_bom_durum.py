import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM|", frappe.db.get_value("Item", "MME 0013", ["item_name", "default_bom", "has_batch_no"], as_dict=True))
    for r in frappe.db.sql("""SELECT name, docstatus, is_active, is_default, quantity, creation, modified
        FROM tabBOM WHERE item='MME 0013' ORDER BY creation""", as_dict=True):
        print("BOM|", dict(r))
    print("AKTIF_WO|", frappe.db.sql("""SELECT name, bom_no, status, docstatus FROM `tabWork Order`
        WHERE production_item='MME 0013' AND docstatus=1 AND status NOT IN ('Closed','Completed','Stopped','Cancelled')
        ORDER BY creation DESC LIMIT 5""", as_dict=True))