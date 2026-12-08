# -*- coding: utf-8 -*-
"""Panel debug: workspace render + yetkiler."""
import json

import frappe
from frappe.desk.desktop import get_desktop_page


def execute():
    for user in ("Administrator", "emrah@furisan.com"):
        frappe.set_user(user)
        print("### USER |", user)
        print("| roller:", [r for r in frappe.get_roles(user) if r in ("System Manager", "Stock Manager", "Accounts Manager", "Workspace Manager")])
        for dt in ("Workspace", "Number Card", "Dashboard Chart", "Report", "GL Entry", "Account"):
            print("|  read", dt, "=", frappe.has_permission(dt, "read", user=user))
        print("|  ws read:", frappe.has_permission("Workspace", "read", doc="Emrah Bey Paneli", user=user))
        pg = get_desktop_page(json.dumps({"workspace": "Emrah Bey Paneli"}))
        print("|  keys:", list(pg.keys()))
        print("|  cards:", len(pg.get("cards") or []), "| charts:", len(pg.get("charts") or []),
              "| shortcuts:", len(pg.get("shortcuts") or []), "| nc:", len(pg.get("number_cards") or []))
        for nc in (pg.get("number_cards") or [])[:3]:
            print("|   NC:", nc.get("label"), "|", nc.get("result"))
        for ch in (pg.get("charts") or [])[:2]:
            print("|   CH:", ch.get("chart_name"))
    frappe.set_user("Administrator")

    # Number Card doc kontrolü
    print()
    print("### NUMBER CARD DOC")
    for n in frappe.get_all("Number Card", filters={"name": ["like", "GG -%"]}, fields=["name", "label", "type", "method", "is_public", "currency", "document_type"]):
        print("|", n)
    print("### WORKSPACE NUMBER CARD ROWS")
    rows = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    for r in rows.number_cards:
        print("|", r.idx, r.number_card_name, "|", r.label)
    print("### CHART ROWS")
    for r in rows.charts:
        print("|", r.idx, r.chart_name)

    # Excel export testi
    print()
    print("### EXPORT TEST")
    try:
        frappe.local.form_dict = frappe._dict({
            "report_name": "Günlük Genel Gider Raporu",
            "filters": json.dumps({"from_date": "2026-01-01"}),
            "file_format": "xlsx",
        })
        from frappe.desk.query_report import export_query
        export_query()
        content = frappe.response.get("filecontent")
        path = "/home/frappe/furisan_gunluk_genel_gider_ERPNext_export.xlsx"
        open(path, "wb").write(content)
        print("| OK | byte:", len(content), "|", path)
    except Exception as e:
        print("| HATA |", str(e)[:250])
    return {}