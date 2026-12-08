# -*- coding: utf-8 -*-
import json

import frappe


def execute():
    r = frappe.get_doc("Report", "Alış Faturaları Raporu")
    res = r.execute_script({"from_date": "2026-01-01", "to_date": "2026-11-05",
                            "supplier": "MA 0027", "company": "Furisan Gıda"})
    cols, data, msg, chart, summary = res
    print("ocak-kasım MA 0027:", len(data), "| toplam:", round(sum(d["grand_total"] for d in data), 2))
    iade = [d for d in data if d["is_return"]]
    print("iade satırı:", len(iade), "| örnek:", iade[0]["name"] if iade else "-")
    for ws_name in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        ws = frappe.get_doc("Workspace", ws_name)
        print(ws_name, "shortcut sayısı:", len(ws.shortcuts), "| blok:", len(json.loads(ws.content)))
    return {}