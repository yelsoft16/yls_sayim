import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### E-127 / ERİTROZİN ARAMA")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE LOWER(item_name) LIKE '%%e-127%%' OR LOWER(item_name) LIKE '%%e127%%'
           OR LOWER(item_name) LIKE '%%eritrozin%%' OR LOWER(item_name) LIKE '%%eritrosin%%'
           OR LOWER(item_name) LIKE '%%127%%'
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])
    return {}