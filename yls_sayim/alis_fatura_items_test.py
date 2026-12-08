# -*- coding: utf-8 -*-
import frappe


def execute():
    r = frappe.get_doc("Report", "Alış Faturaları Raporu")
    cols, data, msg, chart, summary = r.execute_script({"from_date": "2026-10-01", "to_date": "2026-11-05"})
    dolu = [d for d in data if d.get("items")]
    print("satır:", len(data), "| ürün metni dolu:", len(dolu))
    bos = [d["name"] for d in data if not d.get("items")]
    print("boş:", len(bos), bos[:5])
    for d in data[:4]:
        print(d["name"], "|", d["items"][:110])
    uzun = max(len(d["items"]) for d in data)
    print("en uzun metin:", uzun)
    return {}