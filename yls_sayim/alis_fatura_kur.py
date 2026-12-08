# -*- coding: utf-8 -*-
"""Alış Faturaları Raporu'nu kur ve Emrah Bey Paneline ekle."""
import json

import frappe

APP = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/"
RAPOR = "Alış Faturaları Raporu"
ROLLER = ["System Manager", "Accounts Manager", "Accounts User", "Purchase Manager", "Purchase User"]


def execute():
    py = open(APP + "alis_fatura_report_script.py", encoding="utf-8").read()
    js = open(APP + "alis_fatura_report.js", encoding="utf-8").read()

    if frappe.db.exists("Report", RAPOR):
        doc = frappe.get_doc("Report", RAPOR)
    else:
        doc = frappe.new_doc("Report")
        doc.report_name = RAPOR
    doc.ref_doctype = "Purchase Invoice"
    doc.report_type = "Script Report"
    doc.module = "Accounts"
    doc.is_standard = "No"
    doc.disabled = 0
    doc.report_script = py
    doc.javascript = js
    doc.add_total_row = 0
    if not doc.letter_head:
        doc.letter_head = "Company Letterhead - Grey"

    mevcut = [r.role for r in doc.roles]
    for rol in ROLLER:
        if rol not in mevcut:
            doc.append("roles", {"role": rol})
    doc.save(ignore_permissions=True)

    sonuc = []
    for ws_name in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        if not frappe.db.exists("Workspace", ws_name):
            continue
        ws = frappe.get_doc("Workspace", ws_name)
        var = [s for s in ws.shortcuts if s.label == RAPOR]
        if not var:
            ws.append("shortcuts", {
                "type": "Report",
                "label": RAPOR,
                "link_to": RAPOR,
                "report_ref_doctype": "Purchase Invoice",
                "color": "Green",
            })
        blocks = json.loads(ws.content or "[]")
        if not any(b.get("id") == "sc_alis_fatura" for b in blocks):
            yeni = []
            for b in blocks:
                yeni.append(b)
                if b.get("id") == "sc_gg":
                    yeni.append({"id": "sc_alis_fatura", "type": "shortcut",
                                 "data": {"shortcut_name": RAPOR, "col": 3}})
            if not any(x.get("id") == "sc_alis_fatura" for x in yeni):
                yeni.insert(len(yeni) - 1, {"id": "sc_alis_fatura", "type": "shortcut",
                                            "data": {"shortcut_name": RAPOR, "col": 3}})
            ws.content = json.dumps(yeni, ensure_ascii=False)
        ws.save(ignore_permissions=True)
        sonuc.append(ws_name)

    frappe.clear_cache()
    print("rapor:", doc.name, "| roller:", len(doc.roles), "| panel:", sonuc)
    return {}