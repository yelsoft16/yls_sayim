# -*- coding: utf-8 -*-
import json

import frappe


def execute():
    ws = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    print("### shortcuts")
    for s in ws.shortcuts:
        print(s.idx, "|", s.label, "|", s.type, "|", s.link_to, "|", getattr(s, "report_ref_doctype", ""))
    print("### links grupları")
    for l in ws.links:
        print(l.type, "|", l.label, "|", getattr(l, "link_to", ""), "|", getattr(l, "link_type", ""))
    print("### content blokları")
    try:
        blocks = json.loads(ws.content)
        for b in blocks:
            print(b.get("id"), "|", b.get("type"), "|", json.dumps(b.get("data"), ensure_ascii=False)[:120])
    except Exception as e:
        print("content parse hata:", e, ws.content[:300])
    return {}