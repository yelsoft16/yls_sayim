# -*- coding: utf-8 -*-
import frappe


def execute():
    pats = ["%KIFLA%", "%KİFLA%"]
    for p in pats:
        print("##", p)
        print("Item.item_name:", frappe.db.sql(
            "SELECT name, item_name FROM tabItem WHERE item_name LIKE %s LIMIT 20", (p,), as_dict=True))
        print("Item.description:", frappe.db.sql(
            "SELECT name, item_name FROM tabItem WHERE description LIKE %s LIMIT 20", (p,), as_dict=True))
        print("Item.item_code:", frappe.db.sql(
            "SELECT name, item_name FROM tabItem WHERE name LIKE %s LIMIT 20", (p,), as_dict=True))
        print("BOM:", frappe.db.sql(
            "SELECT name, item, item_name FROM tabBOM WHERE name LIKE %s OR item_name LIKE %s LIMIT 20",
            (p, p), as_dict=True))
        print("Stock Entry:", frappe.db.sql(
            "SELECT name, IFNULL(remarks,'') rm FROM `tabStock Entry` WHERE IFNULL(remarks,'') LIKE %s LIMIT 20",
            (p,), as_dict=True))
        print("BOM Item:", frappe.db.sql(
            "SELECT parent, item_code, item_name FROM `tabBOM Item` WHERE item_name LIKE %s LIMIT 20", (p,), as_dict=True))
    # etiket kalemlerinde KIF geçen
    print("## etiket + KIF")
    print(frappe.db.sql("""SELECT name, item_name FROM tabItem
        WHERE item_name LIKE '%ETİKET%' AND (item_name LIKE '%KIF%' OR item_name LIKE '%KİF%' OR IFNULL(description,'') LIKE '%KIF%')
        LIMIT 30""", as_dict=True))
    print("## tüm etiketler (örnek 20)")
    print(frappe.db.sql("SELECT name, item_name FROM tabItem WHERE item_name LIKE '%ETİKET%' LIMIT 20", as_dict=True))
    return {}