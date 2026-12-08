# -*- coding: utf-8 -*-
"""Mevcut Genel Gider raporu/panel durumu keşfi (salt okunur)."""
import json

import frappe


def execute():
    print("### REPORT KAYITLARI")
    for r in frappe.get_all("Report", filters={"name": ["like", "%Genel Gider%"]},
                            fields=["name", "report_type", "ref_doctype", "module", "disabled", "is_standard"], limit=20):
        print("|", r)
    print("| ADI TAM ESLESEN:", frappe.db.exists("Report", "Furisan Günlük Genel Gider Raporu 2026"))

    print()
    print("### DIGER YAPILAR")
    print("| Dashboard:", frappe.get_all("Dashboard", filters={"name": ["like", "%Gider%"]}, pluck="name"))
    print("| Dashboard Chart:", frappe.get_all("Dashboard Chart", filters={"name": ["like", "%Gider%"]},
                                              fields=["name", "chart_type", "report_name", "use_report_chart"]))
    print("| Page:", frappe.get_all("Page", filters={"name": ["like", "%Gider%"]}, pluck="name"))
    print("| Custom HTML Block:", frappe.get_all("Custom HTML Block", filters={"name": ["like", "%Gider%"]}, pluck="name"))
    print("| Number Card:", frappe.get_all("Number Card", filters={"name": ["like", "%GG%"]}, pluck="name"))

    print()
    print("### WORKSPACE DURUMU")
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        d = frappe.get_doc("Workspace", ws)
        hits = [s for s in d.shortcuts if "Genel Gider" in (s.label or "")]
        print("|", ws, "| kısayol:", len(d.shortcuts), "| GG kısayolu:", [(s.label, s.link_to, s.type, s.idx) for s in hits],
              "| NC:", len(d.number_cards), "| chart:", len(d.charts))
        bl = json.loads(d.content or "[]")
        idx = [i for i, b in enumerate(bl) if (b.get("data") or {}).get("shortcut_name") == "Günlük Genel Gider Raporu"]
        print("|   blok sırası:", idx, "| toplam blok:", len(bl))

    print()
    print("### EMRAH YETKİ")
    for dt in ("Report", "Number Card", "Dashboard Chart"):
        print("|", dt, frappe.has_permission(dt, "read", user="emrah@furisan.com"))
    print("| Report doc read:", frappe.has_permission("Report", "read", doc="Günlük Genel Gider Raporu", user="emrah@furisan.com"))
    return {}