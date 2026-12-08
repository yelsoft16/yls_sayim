# -*- coding: utf-8 -*-
import frappe


def execute():
    r = frappe.get_doc("Report", "Alış Faturaları Raporu")
    cols, data, msg, chart, summary = r.execute_script(
        {"from_date": "2026-01-01", "to_date": "2026-11-05",
         "supplier": "SP 0034", "company": "Furisan Gıda Sanayi"})
    print("SP 0034:", len(data), "| toplam:", round(sum(d["grand_total"] for d in data), 2))
    print("filtresiz 2026:", len(r.execute_script({"from_date": "2026-01-01", "to_date": "2026-11-05"})[1]))
    return {}