# -*- coding: utf-8 -*-
import frappe


def execute():
    frappe.set_user("Administrator")
    from frappe.desk.query_report import run
    r = run(report_name="Ambalaj Stok Raporu", filters={"only_stock": 1}, ignore_prepared_report=True, are_default_filters=False)
    print("| SONUÇ ANAHTARLARI |", list(r.keys()))
    for k in ("columns", "result", "summary", "message", "error"):
        v = r.get(k)
        print("|", k, "|", str(v)[:300])
    return {}