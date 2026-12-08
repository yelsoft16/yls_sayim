# -*- coding: utf-8 -*-
"""Export + workspace içerik sırası kontrolü."""
import json

import frappe


def execute():
    frappe.set_user("Administrator")
    doc = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    bl = json.loads(doc.content)
    print("### BLOK SIRASI")
    for b in bl:
        d = b.get("data") or {}
        t = b.get("type")
        if t == "header":
            print("| H |", d.get("text"))
        elif t == "shortcut":
            print("| S |", d.get("shortcut_name"))
        elif t == "number_card":
            print("| NC|", d.get("number_card_name"))
        elif t == "chart":
            print("| CH|", d.get("chart_name"))
        elif t == "card":
            print("| CARD |", d.get("card_name"))

    print()
    print("### EXPORT (Excel)")
    frappe.set_user("emrah@furisan.com")
    try:
        frappe.local.form_dict = frappe._dict({
            "report_name": "Günlük Genel Gider Raporu",
            "filters": json.dumps({"from_date": "2026-01-01"}),
            "file_format_type": "Excel",
        })
        from frappe.desk.query_report import export_query
        export_query()
        content = frappe.response.get("filecontent")
        path = "/home/frappe/furisan_gunluk_genel_gider_ERPNext_export.xlsx"
        open(path, "wb").write(content)
        print("| OK | byte:", len(content))
    except Exception as e:
        print("| HATA |", str(e)[:300])
    frappe.set_user("Administrator")
    return {}