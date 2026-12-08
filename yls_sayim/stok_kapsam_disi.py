# -*- coding: utf-8 -*-
"""Şablonda olmayan ama stokta bulunan kalemler."""
import json

import frappe


def execute():
    tpl = json.load(open("/tmp/tpl_rows.json"))
    codes = set(t["code"] for t in tpl)
    rows = frappe.db.sql("""
        SELECT b.item_code, i.item_name, i.item_group, i.stock_uom, SUM(b.actual_qty) q, SUM(b.stock_value) v
        FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE b.actual_qty<>0
        GROUP BY b.item_code, i.item_name, i.item_group, i.stock_uom
        HAVING SUM(b.actual_qty) <> 0
        ORDER BY i.item_group, b.item_code
    """, as_dict=True)
    disi = [{"code": r["item_code"], "name": r["item_name"], "group": r["item_group"],
             "uom": r["stock_uom"], "qty": float(r["q"]), "value": float(r["v"] or 0)}
            for r in rows if r["item_code"] not in codes]
    json.dump(disi, open("/tmp/kapsam_disi.json", "w"), ensure_ascii=False, indent=1)
    print("kapsam dışı stoklu kalem:", len(disi))
    return {}