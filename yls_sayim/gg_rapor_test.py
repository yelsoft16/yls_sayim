# -*- coding: utf-8 -*-
"""Panel + rapor + Excel export doğrulaması (Emrah kullanıcısı)."""
import frappe
from frappe.desk.query_report import export_query, run

AD = "Günlük Genel Gider Raporu"


def execute():
    frappe.set_user("emrah@furisan.com")
    print("### RAPOR")

    r = run(report_name=AD, filters={"from_date": "2026-01-01"}, ignore_prepared_report=True, are_default_filters=False)
    print("| satır:", len(r.get("result") or []), "| kolon:", len(r.get("columns") or []))
    print("| özet:", [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])][:4])
    print("| chart labels:", (r.get("chart") or {}).get("data", {}).get("labels"))

    print()
    print("### PANEL (get_desktop_page)")
    from frappe.desk.desktop import get_desktop_page
    import json as _json
    page = get_desktop_page(_json.dumps({"workspace": "Emrah Bey Paneli"}))
    cards = page.get("number_cards") or []
    print("| number card sayısı:", len(cards))
    for c in cards:
        print("|  NC |", c.get("label") or c.get("number_card_name"), "|", c.get("result"), "|", c.get("name"))
    charts = page.get("charts") or []
    print("| chart sayısı:", len(charts))
    for c in charts:
        d = c.get("data") or {}
        print("|  CH |", c.get("chart_name") or c.get("label"), "| labels:", (d.get("data") or {}).get("labels"))
    sc = [s.get("label") for s in (page.get("shortcuts") or [])]
    print("| kısayollar:", sc)

    print()
    print("### DİĞER RAPORLAR")
    for nm in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu", "Yardımcı Malzeme Stok Raporu"):
        try:
            x = run(report_name=nm, filters={}, ignore_prepared_report=True, are_default_filters=False)
            print("| OK |", nm, "| satır:", len(x.get("result") or []))
        except Exception as e:
            print("| HATA |", nm, "|", str(e)[:160])

    print()
    print("### EXCEL EXPORT")
    try:
        content = export_query(AD, {"from_date": "2026-01-01"}, file_format="xlsx")
        path = "/home/frappe/furisan_gunluk_genel_gider_ERPNext_export.xlsx"
        open(path, "wb").write(content)
        print("| DOSYA |", path, "| byte:", len(content))
    except Exception as e:
        print("| EXPORT HATA |", str(e)[:300])

    frappe.set_user("Administrator")
    return {}