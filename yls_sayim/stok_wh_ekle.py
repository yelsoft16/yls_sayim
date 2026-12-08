# -*- coding: utf-8 -*-
"""Şablon kalemleri için depo bazlı stok ekle."""
import json

import frappe


def execute():
    d = json.load(open("/tmp/stok_data.json"))
    codes = tuple(d["items"].keys())
    wh = frappe.db.sql("""SELECT item_code, warehouse, actual_qty, stock_value, valuation_rate
        FROM tabBin WHERE item_code IN %(c)s AND actual_qty<>0""", {"c": codes}, as_dict=True)
    for x in wh:
        d["items"][x["item_code"]].setdefault("wh", []).append(
            {"warehouse": x["warehouse"], "qty": float(x["actual_qty"]), "value": float(x["stock_value"]),
             "vr": float(x["valuation_rate"] or 0)})
    json.dump(d, open("/tmp/stok_data.json", "w"), ensure_ascii=False, indent=1)
    print("depo satırı:", len(wh))
    return {}