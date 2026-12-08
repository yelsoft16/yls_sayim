# -*- coding: utf-8 -*-
import frappe


def execute():
    p = "%KIF%"
    print("BOM Item description:", frappe.db.sql(
        "SELECT parent, item_code, description FROM `tabBOM Item` WHERE IFNULL(description,'') LIKE %s LIMIT 20", (p,), as_dict=True))
    print("Item brand:", frappe.db.sql(
        "SELECT name, item_name, brand FROM tabItem WHERE IFNULL(brand,'') LIKE %s LIMIT 20", (p,), as_dict=True))
    print("Customer:", frappe.db.sql(
        "SELECT name, customer_name FROM tabCustomer WHERE customer_name LIKE %s LIMIT 20", (p,), as_dict=True))
    print("Supplier:", frappe.db.sql(
        "SELECT name, supplier_name FROM tabSupplier WHERE supplier_name LIKE %s LIMIT 20", (p,), as_dict=True))
    print("Item name KIF:", frappe.db.sql(
        "SELECT name, item_name FROM tabItem WHERE item_name LIKE %s LIMIT 20", (p,), as_dict=True))
    print("Item group:", frappe.db.sql(
        "SELECT name FROM `tabItem Group` WHERE name LIKE %s LIMIT 20", (p,), as_dict=True))
    return {}