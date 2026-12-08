# -*- coding: utf-8 -*-
"""Emrah Bey Paneli'ne 'Ambalaj Stok' kısayolu ekle (v2)."""
import json

import frappe

LABEL = "Ambalaj Stok"
REPORT = "Ambalaj Stok Raporu"


def ekle(ws_name):
    doc = frappe.get_doc("Workspace", ws_name)
    if any(s.link_to == REPORT for s in doc.shortcuts):
        print(f"| {ws_name} | ZATEN VAR")
        return

    rows = list(doc.shortcuts)
    yeni = doc.append("shortcuts", {
        "type": "Report",
        "link_to": REPORT,
        "label": LABEL,
        "doc_view": "",
        "color": "",
    })
    # append sona ekler; Hammadde'nin hemen arkasına taşı
    rows = [r for r in rows if r.name != yeni.name]
    pos = next((i for i, r in enumerate(rows) if r.link_to == "Hammadde Stok Raporu"), len(rows) - 1)
    rows.insert(pos + 1, yeni)
    doc.shortcuts = rows

    blocks = json.loads(doc.content or "[]")
    if not any(b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == LABEL for b in blocks):
        out = []
        for b in blocks:
            out.append(b)
            if b.get("type") == "shortcut" and (b.get("data") or {}).get("shortcut_name") == "Hammadde Stok":
                out.append({"id": "sc_ambalaj", "type": "shortcut", "data": {"shortcut_name": LABEL, "col": 3}})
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
        print("| content son 5:", sira[-5:])
    return {}