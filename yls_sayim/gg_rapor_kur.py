# -*- coding: utf-8 -*-
"""Günlük Genel Gider Raporu — kurulum + panel entegrasyonu."""
import json

import frappe

AD = "Günlük Genel Gider Raporu"
SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/gunluk_genel_gider_report_script.py"
JS = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/gunluk_genel_gider_report.js"
CHART = "Günlük Genel Gider Trendi"

NC = [
    ("GG - Toplam Genel Gider", "Toplam Genel Gider", "yls_sayim.api.gg_kpi_toplam", "Blue"),
    ("GG - Günlük Genel Gider", "1 Takvim Günlük Genel Gider", "yls_sayim.api.gg_kpi_gunluk_takvim", "Orange"),
    ("GG - Faaliyet Günü Genel Gideri", "1 Çalışma Günlük Genel Gider", "yls_sayim.api.gg_kpi_gunluk_calisma", "Orange"),
    ("GG - Kontrol Gereken Gider", "Kontrol Gereken Gider", "yls_sayim.api.gg_kpi_kontrol", "Red"),
    ("GG - Nakit Günlük", "1 Günlük Nakit Genel Gider", "yls_sayim.api.gg_kpi_gunluk_nakit", "Gray"),
    ("GG - Muhasebesel Günlük", "1 Günlük Muhasebesel Genel Gider", "yls_sayim.api.gg_kpi_gunluk_muhasebesel", "Gray"),
    ("GG - Finansman Günlük", "1 Günlük Finansman Gideri", "yls_sayim.api.gg_kpi_gunluk_finansman", "Gray"),
]

ROLES = ["System Manager", "Accounts Manager", "Accounts User", "Stock Manager", "Stock User",
         "Item Manager", "Sales Manager", "Sales User", "Purchase User",
         "Manufacturing Manager", "Manufacturing User", "Desk User"]


def rapor():
    if frappe.db.exists("Report", AD):
        d = frappe.get_doc("Report", AD)
    else:
        d = frappe.get_doc({
            "doctype": "Report",
            "report_name": AD,
            "ref_doctype": "Account",
            "report_type": "Script Report",
            "is_standard": "No",
            "module": "Accounts",
            "letter_head": "Company Letterhead - Grey",
            "add_total_row": 0,
            "disabled": 0,
        })
    d.report_script = open(SCRIPT).read()
    d.javascript = open(JS).read()
    d.roles = []
    for r in ROLES:
        d.append("roles", {"role": r})
    if d.is_new():
        d.insert(ignore_permissions=True)
        print("| RAPOR OLUŞTURULDU |", d.name)
    else:
        d.save(ignore_permissions=True)
        print("| RAPOR GÜNCELLENDİ |", d.name)
    frappe.db.commit()


def kartlar():
    for name, label, method, color in NC:
        if frappe.db.exists("Number Card", name):
            d = frappe.get_doc("Number Card", name)
        else:
            d = frappe.new_doc("Number Card")
            d.name = name
        d.label = label
        d.type = "Custom"
        d.method = method
        d.document_type = "GL Entry"
        d.is_public = 1
        d.show_full_number = 1
        d.currency = "TRY"
        d.color = color
        if d.is_new():
            d.insert(ignore_permissions=True, set_name=name)
        else:
            d.save(ignore_permissions=True)
        print("| KART |", name, "|", method)
    frappe.db.commit()


def grafik():
    if frappe.db.exists("Dashboard Chart", CHART):
        d = frappe.get_doc("Dashboard Chart", CHART)
    else:
        d = frappe.new_doc("Dashboard Chart")
    d.chart_name = CHART
    d.chart_type = "Report"
    d.report_name = AD
    d.use_report_chart = 1
    d.is_public = 1
    d.module = "Accounts"
    d.filters_json = "[]"
    if d.is_new():
        d.insert(ignore_permissions=True)
        print("| GRAFİK OLUŞTURULDU |", d.name)
    else:
        d.save(ignore_permissions=True)
        print("| GRAFİK GÜNCELLENDİ |", d.name)
    frappe.db.commit()


def panel(ws_name):
    doc = frappe.get_doc("Workspace", ws_name)
    blocks = json.loads(doc.content or "[]")

    # kısayol
    if not any(s.link_to == AD for s in doc.shortcuts):
        rows = list(doc.shortcuts)
        row = doc.append("shortcuts", {"type": "Report", "link_to": AD, "label": AD, "doc_view": "", "color": ""})
        rows = [r for r in rows if r.name != row.name]
        pos = next((i for i, r in enumerate(rows) if r.link_to == "Aylık Ödeme Listesi Raporu"), len(rows) - 1)
        rows.insert(pos + 1, row)
        doc.shortcuts = rows
        print("|", ws_name, "| kısayol eklendi")

    # içerik blokları
    if not any(b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == AD for b in blocks):
        out = []
        for b in blocks:
            out.append(b)
            if b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == "Aylık Ödeme Listesi":
                out.append({"id": "sc_gg", "type": "shortcut", "data": {"shortcut_name": AD, "col": 3}})
                out.append({"id": "hdr_gg", "type": "header", "data": {"text": "Günlük Genel Gider Özeti", "level": 4, "col": 12}})
                for i, (name, label, method, color) in enumerate(NC):
                    out.append({"id": "nc_gg_%d" % i, "type": "number_card", "data": {"number_card_name": name, "col": 3}})
                out.append({"id": "ch_gg", "type": "chart", "data": {"chart_name": CHART, "col": 12}})
        doc.content = json.dumps(out, ensure_ascii=False)

    # number card + chart child rows
    mevcut_nc = {x.number_card_name for x in (doc.number_cards or [])}
    for name, label, method, color in NC:
        if name not in mevcut_nc:
            doc.append("number_cards", {"number_card_name": name, "label": label})
    mevcut_ch = {x.chart_name for x in (doc.charts or [])}
    if CHART not in mevcut_ch:
        doc.append("charts", {"chart_name": CHART, "label": CHART})

    # sıralama: içerik sırasına göre
    bl = json.loads(doc.content)
    sc_sira = [b["data"].get("shortcut_name") for b in bl if b.get("type") == "shortcut"]
    rows = list(doc.shortcuts)
    rows.sort(key=lambda r: (sc_sira.index(r.label) if r.label in sc_sira else 999))
    for i, r in enumerate(rows):
        r.idx = i + 1
    doc.shortcuts = rows
    nc_sira = [b["data"].get("number_card_name") for b in bl if b.get("type") == "number_card"]
    nrows = list(doc.number_cards)
    nrows.sort(key=lambda r: (nc_sira.index(r.number_card_name) if r.number_card_name in nc_sira else 999))
    for i, r in enumerate(nrows):
        r.idx = i + 1
    doc.number_cards = nrows

    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print("|", ws_name, "| içerik güncellendi | blok:", len(bl), "| kısayol:", len(doc.shortcuts),
          "| NC:", len(doc.number_cards), "| chart:", len(doc.charts))


def execute():
    frappe.set_user("Administrator")
    rapor()
    kartlar()
    grafik()
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        panel(ws)

    # test (emrah)
    from frappe.desk.query_report import run
    frappe.set_user("emrah@furisan.com")
    r = run(report_name=AD, filters={"from_date": "2026-01-01"}, ignore_prepared_report=True, are_default_filters=False)
    res = r.get("result") or []
    print()
    print("| TEST | satır:", len(res))
    print("| ÖZET |", [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])])
    ch = (r.get("chart") or {}).get("data", {})
    print("| CHART |", ch.get("labels"))
    for ds in ch.get("datasets", []):
        print("|   DS |", ds.get("name"), ds.get("values"))
    print("| MESAJ |", (r.get("message") or "")[:120])
    print("| İLK SATIR |", [(k, res[0].get(k)) for k in ("account", "account_name", "amount", "category", "include")] if res else None)
    for fn in ("gg_kpi_toplam", "gg_kpi_gunluk_takvim", "gg_kpi_gunluk_calisma", "gg_kpi_kontrol"):
        print("| KPI |", fn, "|", frappe.get_attr("yls_sayim.api." + fn)())
    frappe.set_user("Administrator")
    return {}