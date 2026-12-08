import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== ELMA/DOLGU/PURE iceren urun kartlari ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled, has_batch_no
               FROM `tabItem`
               WHERE (name LIKE %s OR item_name LIKE %s)
               ORDER BY name""",
            ("%ELMA%", "%ELMA%"), as_dict=True):
        print("I1|", r["name"], "|", r["item_name"], "|", r["item_group"], "| dis:", r["disabled"],
              "| batch:", r["has_batch_no"])
    print()
    print("== DOLGU iceren urun kartlari ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled, has_batch_no
               FROM `tabItem`
               WHERE name LIKE %s OR item_name LIKE %s
               ORDER BY name""",
            ("%DOLGU%", "%DOLGU%"), as_dict=True):
        print("I2|", r["name"], "|", r["item_name"], "|", r["item_group"], "| dis:", r["disabled"],
              "| batch:", r["has_batch_no"])
    print()
    print("== PURE iceren urun kartlari ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled, has_batch_no
               FROM `tabItem`
               WHERE name LIKE %s OR item_name LIKE %s
               ORDER BY name""",
            ("%PÜRE%", "%PÜRE%"), as_dict=True):
        print("I3|", r["name"], "|", r["item_name"], "|", r["item_group"], "| dis:", r["disabled"],
              "| batch:", r["has_batch_no"])