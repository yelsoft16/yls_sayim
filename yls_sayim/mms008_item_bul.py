import frappe


def execute():
    # MMŞ kodlu ürünleri bul
    items = frappe.db.sql(
        "SELECT name, item_name, disabled FROM `tabItem` WHERE name LIKE 'MM%%%' AND name LIKE '%8%' ORDER BY name",
        as_dict=True,
    )
    print("ITEMS_8|", items)
    items8 = frappe.db.sql(
        "SELECT name, item_name FROM `tabItem` WHERE name LIKE 'MMŞ 00%%' ORDER BY name",
        as_dict=True,
    )
    print("ITEMS_MMS|", items8)