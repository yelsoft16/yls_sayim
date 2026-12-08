import frappe


def execute():
    # Elma dolgu ürünlerini bul (dolgu/dolgulu varyasyonları + elma içerenler)
    rows = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, disabled, has_batch_no
           FROM `tabItem`
           WHERE (item_name LIKE '%DOLGU%' OR name LIKE '%DOLGU%' OR item_name LIKE '%ELMA%')
           ORDER BY name""",
        as_dict=True,
    )
    print("TOPLAM_ESLESEN|", len(rows))
    for r in rows:
        print("ITEM|", r["name"], "|", r["item_name"], "|", r["item_group"],
              "|disabled=", r["disabled"], "|uom=", r["stock_uom"], "|batch=", r["has_batch_no"])