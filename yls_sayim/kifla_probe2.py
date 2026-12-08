# -*- coding: utf-8 -*-
import frappe


def execute():
    pats = ["%KIFL%", "%KİF%", "%KFL%", "%KAFL%", "%KAFLA%", "%KFLA%", "%KIFLA%"]
    for p in pats:
        rows = frappe.db.sql("SELECT name, item_name FROM tabItem WHERE item_name LIKE %s LIMIT 15", (p,), as_dict=True)
        if rows:
            print(p, "->", rows)
    rows = frappe.db.sql("""SELECT name, item_name FROM tabItem
        WHERE item_name LIKE '%K_L_A%' OR item_name LIKE '%K__LA%' LIMIT 30""", as_dict=True)
    print("desen:", rows)
    return {}