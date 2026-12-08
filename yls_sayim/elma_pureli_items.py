import frappe


def execute():
    print("== PÜRELİ / ELMA DOLGU ürün adayları ==")
    rows = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled, has_batch_no, stock_uom
           FROM `tabItem`
           WHERE (item_name LIKE '%%PÜRELİ%%' OR item_name LIKE '%%PURELI%%')
           ORDER BY name""", as_dict=True)
    for r in rows:
        print("ITEM|", r["name"], "|", r["item_name"], "|", r["item_group"],
              "|disabled=", r["disabled"], "|batch=", r["has_batch_no"], "|", r["stock_uom"])
    print("TOTAL|", len(rows))

    print()
    print("== ELMA + DOLGU içeren ürünler ==")
    rows2 = frappe.db.sql(
        """SELECT name, item_name, disabled, has_batch_no
           FROM `tabItem`
           WHERE item_name LIKE '%%ELMA%%' AND item_name LIKE '%%DOLGU%%'
           ORDER BY name""", as_dict=True)
    for r in rows2:
        print("ITEM2|", r["name"], "|", r["item_name"], "|disabled=", r["disabled"], "|batch=", r["has_batch_no"])
    print("TOTAL2|", len(rows2))