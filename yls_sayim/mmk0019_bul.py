import frappe


def execute():
    # Ürün kartı + olası pasif/aktif çift
    it = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, disabled, has_batch_no
           FROM `tabItem` WHERE name LIKE '%%MMK 0019%%' ORDER BY name""",
        as_dict=True)
    print("ITEM|")
    for r in it:
        print("  ", r["name"], "|", r["item_name"], "|", r["item_group"],
              "|disabled=", r["disabled"], "|uom=", r["stock_uom"])

    # Benzer adlı diğer kodlar (mükerrer kart kontrolü)
    if it:
        ad = it[0]["item_name"]
        benzer = frappe.db.sql(
            """SELECT name, item_name, disabled FROM `tabItem`
               WHERE item_name = %s ORDER BY name""", ad, as_dict=True)
        print("AYNI_AD|")
        for r in benzer:
            print("  ", r["name"], "|", r["item_name"], "|disabled=", r["disabled"])