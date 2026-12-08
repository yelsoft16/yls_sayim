# -*- coding: utf-8 -*-
"""Emrah Bey Paneli'ne 'Ambalaj Stok' kısayolu ekle."""
import json

import frappe

LABEL = "Ambalaj Stok"
REPORT = "Ambalaj Stok Raporu"


def ekle(ws_name):
    doc = frappe.get_doc("Workspace", ws_name)
    mevcut = [s.link_to for s in doc.shortcuts]
    if REPORT in mevcut:
        print(f"| {ws_name} | ZATEN VAR")
        return

    yeni = []
    eklendi = False
    for s in doc.shortcuts:
        yeni.append({
            "type": s.type,
            "link_to": s.link_to,
            "url": s.url,
            "doc_view": s.doc_view,
            "kanban_board": s.kanban_board,
            "label": s.label,
            "icon": s.icon,
            "color": s.color,
            "format": s.format,
            "report_ref_doctype": s.report_ref_doctype,
            "restrict_to_domain": s.restrict_to_domain,
            "stats_filter": s.stats_filter,
        })
        if s.link_to == "Hammadde Stok Raporu" and not eklendi:
            yeni.append({
                "type": "Report",
                "link_to": REPORT,
                "label": LABEL,
                "doc_view": "",
                "color": "",
            })
            eklendi = True
    if not eklendi:
        yeni.append({"type": "Report", "link_to": REPORT, "label": LABEL})

    blocks = json.loads(doc.content or "[]")
    var = any(b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == LABEL for b in blocks)
    if not var:
        out = []
        for b in blocks:
            out.append(b)
            if b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == "Hammadde Stok":
                out.append({"id": "sc_ambalaj", "type": "shortcut", "data": {"shortcut_name": LABEL, "col": 3}})

    doc.shortcuts = yeni
    doc.content = json.dumps(out, ensure_ascii=False)
    doc.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"| {ws_name} | EKLENDİ | kısayol sayısı:", len(doc.shortcuts))


def execute():
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        ekle(ws)

    print()
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        doc = frappe.get_doc("Workspace", ws)
        print("###", ws)
        for s in doc.shortcuts:
            if s.link_to in ("Hammadde Stok Raporu", REPORT, "Mamul ve Yarı Mamul Stok Raporu"):
                print("| idx:", s.idx, "|", s.label, "→", s.link_to, "|", s.type)
        bl = json.loads(doc.content)
        sira = [b["data"].get("shortcut_name") for b in bl if b.get("type") == "shortcut"]
        print("| content sırası (Stok bölümü):", sira[-5:])
    return {}