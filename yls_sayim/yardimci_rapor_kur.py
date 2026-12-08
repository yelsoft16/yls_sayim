# -*- coding: utf-8 -*-
"""Yardımcı Malzeme Stok Raporu oluştur + panele ekle + doğrula."""
import json

import frappe

AD = "Yardımcı Malzeme Stok Raporu"
SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/yardimci_stok_report_script.py"
JS = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/yardimci_stok_report.js"
LABEL = "Yardımcı Malzeme Stok"


def rapor_olustur():
    src = frappe.get_doc("Report", "Hammadde Stok Raporu")
    if frappe.db.exists("Report", AD):
        d = frappe.get_doc("Report", AD)
        d.report_script = open(SCRIPT).read()
        d.javascript = open(JS).read()
        d.save(ignore_permissions=True)
        print("| RAPOR GÜNCELLENDİ |", AD)
    else:
        d = frappe.get_doc({
            "doctype": "Report",
            "report_name": AD,
            "ref_doctype": "Item",
            "report_type": "Script Report",
            "is_standard": "No",
            "module": "Stock",
            "letter_head": src.letter_head,
            "add_total_row": 0,
            "disabled": 0,
            "report_script": open(SCRIPT).read(),
            "javascript": open(JS).read(),
        })
        d.insert(ignore_permissions=True)
        print("| RAPOR OLUŞTURULDU |", d.name)
    frappe.db.commit()


def panele_ekle(ws_name):
    doc = frappe.get_doc("Workspace", ws_name)
    if any(s.link_to == AD for s in doc.shortcuts):
        print(f"| {ws_name} | ZATEN VAR")
        return

    rows = list(doc.shortcuts)
    yeni = doc.append("shortcuts", {
        "type": "Report",
        "link_to": AD,
        "label": LABEL,
        "doc_view": "",
        "color": "",
    })
    rows = [r for r in rows if r.name != yeni.name]
    pos = next((i for i, r in enumerate(rows) if r.link_to == "Ambalaj Stok Raporu"), None)
    if pos is None:
        pos = next((i for i, r in enumerate(rows) if r.link_to == "Hammadde Stok Raporu"), len(rows) - 1)
    rows.insert(pos + 1, yeni)
    doc.shortcuts = rows

    blocks = json.loads(doc.content or "[]")
    if not any(b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == LABEL for b in blocks):
        out = []
        for b in blocks:
            out.append(b)
            if b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") in ("Ambalaj Stok", "Hammadde Stok"):
                if not any((x.get("data") or {}).get("shortcut_name") == LABEL for x in out):
                    out.append({"id": "sc_yardimci", "type": "shortcut", "data": {"shortcut_name": LABEL, "col": 3}})
        doc.content = json.dumps(out, ensure_ascii=False)

    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"| {ws_name} | EKLENDİ")


def sira_duzelt(ws_name):
    doc = frappe.get_doc("Workspace", ws_name)
    blocks = json.loads(doc.content or "[]")
    sira = [b["data"].get("shortcut_name") for b in blocks if b.get("type") == "shortcut"]
    rows = list(doc.shortcuts)
    rows.sort(key=lambda r: (sira.index(r.label) if r.label in sira else 999))
    for i, r in enumerate(rows):
        r.idx = i + 1
    doc.shortcuts = rows
    doc.save(ignore_permissions=True)
    frappe.db.commit()


def execute():
    rapor_olustur()
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        panele_ekle(ws)
        sira_duzelt(ws)

    print()
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        doc = frappe.get_doc("Workspace", ws)
        print("###", ws)
        for s in doc.shortcuts:
            if s.link_to in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu", AD, "Mamul ve Yarı Mamul Stok Raporu"):
                print("|   idx:", s.idx, "|", s.label, "→", s.link_to)

    # uçtan uca test
    from frappe.desk.query_report import run
    frappe.set_user("emrah@furisan.com")
    r = run(report_name=AD, filters={}, ignore_prepared_report=True, are_default_filters=False)
    res = r.get("result") or []
    print()
    print("| EMRAH TEST | satır:", len(res), "| özet:", [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])])
    print("| TOPLAM |", f"{sum((x.get('stock_value') or 0) for x in res if isinstance(x, dict)):,.2f}")
    r2 = run(report_name=AD, filters={"only_stock": 0}, ignore_prepared_report=True, are_default_filters=False)
    print("| ONLY_STOCK=0 | satır:", len(r2.get("result") or []), "| özet:", [(x.get("label"), x.get("value")) for x in (r2.get("report_summary") or [])])
    r3 = run(report_name=AD, filters={"warehouse": "Yardımcı Malzeme - FURISAN"}, ignore_prepared_report=True, are_default_filters=False)
    print("| DEPO TEST | satır:", len(r3.get("result") or []), "| toplam:", f"{sum((x.get('stock_value') or 0) for x in (r3.get('result') or []) if isinstance(x, dict)):,.2f}")
    neg = [x for x in res if isinstance(x, dict) and (x.get("qty") or 0) < 0]
    print("| NEGATİF |", len(neg), [(x["item_code"], x["qty"]) for x in neg])
    gruplar = {x.get("item_group") for x in (r2.get("result") or []) if isinstance(x, dict)}
    print("| GRUPLAR (only_stock=0) |", gruplar)

    # diğer raporlar çalışıyor mu
    for ad2 in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu"):
        rr = run(report_name=ad2, filters={}, ignore_prepared_report=True, are_default_filters=False)
        print("| DİĞER RAPOR |", ad2, "| satır:", len(rr.get("result") or []))
    frappe.set_user("Administrator")
    return {}