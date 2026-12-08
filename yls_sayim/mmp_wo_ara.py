import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== MMP 0002 TUM WO'LAR ==")
    for w in frappe.db.sql("""SELECT name, production_item, status, docstatus, qty, bom_no, creation
        FROM `tabWork Order` WHERE production_item LIKE 'MMP 0002%%' OR production_item LIKE '%%MMP%%'
        ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("WO|", dict(w))
    print("== SON 8 WO (tum) ==")
    for w in frappe.db.sql("""SELECT name, production_item, status, docstatus, qty, bom_no, creation
        FROM `tabWork Order` ORDER BY creation DESC LIMIT 8""", as_dict=True):
        print("SONWO|", dict(w))
    print("== MMP ITEM KARTLARI ==")
    for i in frappe.db.sql("""SELECT name, item_name, stock_uom, disabled, default_bom
        FROM tabItem WHERE name LIKE 'MMP%%' ORDER BY name""", as_dict=True):
        print("ITEM_MMP|", dict(i))