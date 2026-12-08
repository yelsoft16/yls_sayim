# -*- coding: utf-8 -*-
"""Dashboard Chart canlı veri testi."""
import frappe


def execute():
    frappe.set_user("emrah@furisan.com")
    from frappe.desk.doctype.dashboard_chart.dashboard_chart import get
    for kwargs in ({"chart_name": "Günlük Genel Gider Trendi"},):
        try:
            r = get(**kwargs)
            print("| OK |", kwargs, "| keys:", list(r.keys()) if hasattr(r, "keys") else type(r))
            print("| labels:", (r.get("data") or {}).get("labels") if hasattr(r, "get") else r)
        except Exception as e:
            print("| HATA |", kwargs, "|", str(e)[:250])
    frappe.set_user("Administrator")
    return {}