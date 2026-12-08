# -*- coding: utf-8 -*-
"""Nihai test: filtre, export, doküman alanları."""
import json

import frappe
from frappe.desk.query_report import run

AD = "Günlük Genel Gider Raporu"


def execute():
    d = frappe.get_doc("Report", AD)
    print("### RAPOR DOC")
    print("| ad:", d.name, "| tür:", d.report_type, "| ref:", d.ref_doctype, "| modül:", d.module,
          "| disabled:", d.disabled, "| roller:", len(d.roles), "| script byte:", len(d.report_script or ""),
          "| js byte:", len(d.javascript or ""))

    print()
    print("### EYLÜL FİLTRESİ")
    frappe.set_user("emrah@furisan.com")
    r = run(report_name=AD, filters={"from_date": "2026-09-01", "to_date": "2026-09-30"},
            ignore_prepared_report=True, are_default_filters=False)
    print("| satır:", len(r.get("result") or []))
    print("| özet:", [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])])
    print("| chart:", (r.get("chart") or {}).get("data"))

    print()
    print("### VARSAYILAN")
    r2 = run(report_name=AD, filters={}, ignore_prepared_report=True, are_default_filters=True)
    ss = r2.get("report_summary") or []
    print("| kart sayısı:", len(ss), "|", [x.get("label") for x in ss])
    print("| toplam:", [x.get("value") for x in ss if x.get("label") == "Toplam Genel Gider"])

    print()
    print("### EXPORT (Excel) — yeniden")
    frappe.local.form_dict = frappe._dict({
        "report_name": AD,
        "filters": json.dumps({"from_date": "2026-01-01"}),
        "file_format_type": "Excel",
    })
    from frappe.desk.query_report import export_query
    export_query()
    content = frappe.response.get("filecontent")
    path = "/home/frappe/furisan_gunluk_genel_gider_ERPNext_export.xlsx"
    open(path, "wb").write(content)
    print("| byte:", len(content))

    from openpyxl import load_workbook
    wb = load_workbook(path)
    ws = wb.active
    print("| sheet:", ws.title, "| satır:", ws.max_row, "| kolon:", ws.max_column)
    print("| başlık:", [ws.cell(row=1, column=i).value for i in range(1, ws.max_column + 1)])
    print("| ilk veri:", [ws.cell(row=2, column=i).value for i in range(1, ws.max_column + 1)])

    frappe.set_user("Administrator")
    print()
    print("### PANEL ÖZET")
    for ws_name in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        w = frappe.get_doc("Workspace", ws_name)
        block = json.loads(w.content)
        types = {}
        for b in block:
            types[b.get("type")] = types.get(b.get("type"), 0) + 1
        print("|", ws_name, "| kısayol:", len(w.shortcuts), "| NC:", len(w.number_cards), "| chart:", len(w.charts),
              "| blok tipleri:", types, "| rapor kısayolu var:", any(s.link_to == AD for s in w.shortcuts))
    return {}