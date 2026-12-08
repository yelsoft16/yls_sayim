import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())
    print("### ARMUT / TENeke AMBALAJ ADAYLARI")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE (LOWER(item_name) LIKE '%%armut%%' OR LOWER(item_name) LIKE '%%teneke%%')
          AND item_group LIKE '%%AMBALAJ%%'
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### TÜM ARMUT İÇEREN ÜRÜNLER (grup fark etmez)")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem` WHERE LOWER(item_name) LIKE '%%armut%%' ORDER BY item_group, name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])
    return {}