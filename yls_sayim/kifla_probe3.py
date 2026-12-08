# -*- coding: utf-8 -*-
import frappe


def execute():
    q = """SELECT name, item_name FROM tabItem
           WHERE item_name REGEXP 'K[İI]?F[L]|K[İI]FL|K[ÜU]FL|KIF|KFLA' LIMIT 30"""
    print("regexp:", frappe.db.sql(q, as_dict=True))
    for p in ("%KİVİ%", "%KIVI%", "%KİFLA%", "%KÜFLA%", "%KUFLA%", "%KIFLİ%", "%KİFLE%"):
        r = frappe.db.sql("SELECT name, item_name FROM tabItem WHERE item_name LIKE %s LIMIT 8", (p,), as_dict=True)
        if r:
            print(p, r)
    return {}