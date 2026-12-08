# -*- coding: utf-8 -*-
"""Uçtan uca doğrulama: Emrah ile panel + rapor + KPI + kısayol bütünlüğü."""
import json

import frappe
from frappe.desk.query_report import run

AD = "Günlük Genel Gider Raporu"


def execute():
    frappe.set_user("emrah@furisan.com")

    print("### 1-2. PANEL VE KISAYOL")
    ws = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    sc = [s for s in ws.shortcuts if s.label == AD]
    print("| panel açılır:", bool(ws), "| kısayol:", [(s.label, s.link_to, s.type, s.idx) for s in sc])
    print("| hedef Report var:", frappe.db.exists("Report", sc[0].link_to) if sc else None)

    print()
    print("### 3-4. RAPOR CANLI ÇALIŞMA (varsayılan)")
    r = run(report_name=AD, filters={"from_date": "2026-01-01"}, ignore_prepared_report=True, are_default_filters=False)
    res = r.get("result") or []
    ss = {x.get("label"): x.get("value") for x in (r.get("report_summary") or [])}
    print("| satır:", len(res), "| toplam:", ss.get("Toplam Genel Gider"),
          "| takvim:", ss.get("1 Takvim Günlük"), "| çalışma:", ss.get("1 Çalışma Günlük"),
          "| kontrol:", ss.get("Kontrol Gereken Gider"))
    print("| chart:", (r.get("chart") or {}).get("data", {}).get("labels"))
    print("| uyarı bandı:", "VAR" if (r.get("message") or "").find("Veri Eksikliği") >= 0 else "YOK")
    print("| satır toplamı (dahil):", round(sum(x.get("amount", 0) for x in res if x.get("include") == "Evet"), 2))

    print()
    print("### 5. TARİH FİLTRESİ (Ekim)")
    r2 = run(report_name=AD, filters={"from_date": "2026-10-01", "to_date": "2026-10-31"},
             ignore_prepared_report=True, are_default_filters=False)
    s2 = {x.get("label"): x.get("value") for x in (r2.get("report_summary") or [])}
    print("| toplam:", s2.get("Toplam Genel Gider"), "| gün:", s2.get("Takvim / Çalışma Günü"),
          "| takvim günlük:", s2.get("1 Takvim Günlük"))
    print("| satır:", len(r2.get("result") or []))

    print()
    print("### 6. KPI ↔ RAPOR EŞLEŞMESİ")
    kpi = {
        "Toplam": (frappe.get_attr("yls_sayim.api.gg_kpi_toplam")()["value"], ss.get("Toplam Genel Gider")),
        "Takvim": (frappe.get_attr("yls_sayim.api.gg_kpi_gunluk_takvim")()["value"], ss.get("1 Takvim Günlük")),
        "Çalışma": (frappe.get_attr("yls_sayim.api.gg_kpi_gunluk_calisma")()["value"], ss.get("1 Çalışma Günlük")),
        "Kontrol": (frappe.get_attr("yls_sayim.api.gg_kpi_kontrol")()["value"], ss.get("Kontrol Gereken Gider")),
        "Nakit": (frappe.get_attr("yls_sayim.api.gg_kpi_gunluk_nakit")()["value"], ss.get("Nakit Günlük")),
        "Muhasebesel": (frappe.get_attr("yls_sayim.api.gg_kpi_gunluk_muhasebesel")()["value"], ss.get("Muhasebesel Günlük")),
        "Finansman": (frappe.get_attr("yls_sayim.api.gg_kpi_gunluk_finansman")()["value"], ss.get("Finansman Günlük")),
    }
    for k, (a, b) in kpi.items():
        print("|", k, "| KPI:", a, "| rapor:", b, "| eşit:", round(a, 2) == round(float(b or 0), 2))

    print()
    print("### 7. DİĞER KISAYOLLAR SAĞLAM MI")
    bad = []
    for s in ws.shortcuts:
        if s.type == "Report" and not frappe.db.exists("Report", s.link_to):
            bad.append((s.label, s.link_to))
        if s.type != "Report" and s.link_to and not frappe.db.exists("DocType", s.link_to) and not frappe.db.exists("Page", s.link_to):
            if s.type in ("DocType", "Page") and not frappe.db.exists(s.type, s.link_to):
                bad.append((s.label, s.link_to))
    print("| kısayol:", len(ws.shortcuts), "| kırık:", bad)
    print("| Excel/URL shortcut:", [s.label for s in ws.shortcuts if (s.link_to or "").lower().endswith((".xlsx", ".csv"))])

    print()
    print("### 8. DİĞER RAPORLAR")
    for nm in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu", "Yardımcı Malzeme Stok Raporu"):
        try:
            x = run(report_name=nm, filters={}, ignore_prepared_report=True, are_default_filters=False)
            print("| OK |", nm, len(x.get("result") or []))
        except Exception as e:
            print("| HATA |", nm, str(e)[:120])

    frappe.set_user("Administrator")
    return {}