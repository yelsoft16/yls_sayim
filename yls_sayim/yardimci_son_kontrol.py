import json

import frappe


def execute():
    AD = "Yardımcı Malzeme Stok Raporu"
    d = frappe.get_doc("Report", AD)
    print("| RAPOR |", d.name, "| tip:", d.report_type, "| standart:", d.is_standard, "| modül:", d.module,
          "| ref:", d.ref_doctype, "| letter_head:", d.letter_head, "| disabled:", d.disabled)
    print("| ROLLER |", [x.role for x in (d.roles or [])])
    print("| SCRIPT SON |", (d.report_script or "")[-30:].replace("\n", "\\n"))

    frappe.set_user("emrah@furisan.com")
    print("| EMRAH is_permitted |", d.is_permitted())
    print("| ITEM read |", frappe.has_permission("Item", "read"))
    frappe.set_user("Administrator")

    print()
    for ws in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        w = frappe.get_doc("Workspace", ws)
        bl = json.loads(w.content)
        sira = [b["data"].get("shortcut_name") for b in bl if b.get("type") == "shortcut"]
        print("|", ws, "| içerik:", sira)
        print("|   kısayol kaydı:", [(s.idx, s.label, s.link_to) for s in w.shortcuts if s.link_to == AD])

    print()
    print("| HAMMADDE RAPOR modified |", frappe.db.get_value("Report", "Hammadde Stok Raporu", "modified"))
    print("| AMBALAJ RAPOR modified |", frappe.db.get_value("Report", "Ambalaj Stok Raporu", "modified"))
    print("| YARDIMCI RAPOR modified |", frappe.db.get_value("Report", AD, "modified"))
    return {}