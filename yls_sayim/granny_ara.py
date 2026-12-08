import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### GRANNY ÜRÜN ARAMA")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem` WHERE LOWER(item_name) LIKE '%%granny%%' ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### ELMA HAMMADDE KARTLARI")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem` WHERE item_group='HAMMADDE' AND LOWER(item_name) LIKE '%%elma%%' ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["stock_uom"], "| pasif:", r["disabled"])
    return {}