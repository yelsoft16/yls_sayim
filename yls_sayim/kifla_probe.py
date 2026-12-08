# -*- coding: utf-8 -*-
import frappe


def execute():
    for pat in ("%KIFLA%", "%KİFLA%", "%KIFL%", "%KİFL%", "%KIVLA%", "%KİVLA%"):
        rows = frappe.db.sql("SELECT name, item_name FROM tabItem WHERE UPPER(item_name) LIKE %s",
                             (pat.replace("İ", "I").upper(),), as_dict=True)
        print(pat, "->", rows[:10])
    rows = frappe.db.sql("""SELECT name, item_name FROM tabItem WHERE item_name LIKE '%FLA%' LIMIT 20""", as_dict=True)
    print("FLA:", rows)
    return {}