# -*- coding: utf-8 -*-
"""Workspace shortcut idx sırasını content ile eşitle."""
import json

import frappe


def execute():
    frappe.set_user("Administrator")
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        doc = frappe.get_doc("Workspace", ws)
        blocks = json.loads(doc.content or "[]")
        sira = [b["data"].get("shortcut_name") for b in blocks if b.get("type") == "shortcut"]
        rows = list(doc.shortcuts)
        rows.sort(key=lambda r: (sira.index(r.label) if r.label in sira else 999))
        for i, r in enumerate(rows):
            r.idx = i + 1
        doc.shortcuts = rows
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("|", ws, "| güncellendi")
        for r in doc.shortcuts:
            if r.link_to in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu", "Mamul ve Yarı Mamul Stok Raporu"):
                print("|   idx:", r.idx, "|", r.label, "→", r.link_to)

    print()
    print("### DB SIRASI")
    for r in frappe.db.sql(
        "SELECT parent, idx, label, link_to FROM `tabWorkspace Shortcut` WHERE parent LIKE '%%Emrah%%' ORDER BY parent, idx",
        as_dict=True):
        print("|", r["parent"], "|", r["idx"], "|", r["label"], "|", r["link_to"])
    return {}