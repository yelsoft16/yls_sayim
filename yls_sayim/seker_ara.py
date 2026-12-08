import frappe


def execute():
    print("### ŞEKER ÜRÜNLERİ (HAMMADDE/YARDIMCI)")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled, last_purchase_rate
        FROM `tabItem`
        WHERE LOWER(item_name) LIKE '%%şeker%%' OR LOWER(item_name) LIKE '%%seker%%' OR LOWER(item_name) = 'şeker'
        ORDER BY item_group, name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"], "| last_pr:", r["last_purchase_rate"])
    return {}