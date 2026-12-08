import frappe


def execute():
    print("### PORTAKAL KABUĞU / 6X6 ARAMA")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE LOWER(item_name) LIKE '%%kabuk%%' OR LOWER(item_name) LIKE '%%6x6%%' OR LOWER(item_name) LIKE '%%6 x 6%%'
           OR (LOWER(item_name) LIKE '%%portakal%%' AND LOWER(item_name) LIKE '%%kabuk%%')
        ORDER BY item_group, name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### 'PORTAKAL' İÇEREN TÜM ÜRÜNLER (yardımcı/hammadde)")
    for r in frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE LOWER(item_name) LIKE '%%portakal%%' ORDER BY item_group, name",
        as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])
    return {}