# -*- coding: utf-8 -*-
"""Emrah Bey Paneli + rapor uçtan uca doğrulama."""
import frappe


def execute():
    from frappe.desk.query_report import run

    frappe.set_user("emrah@furisan.com")
    print("### KULLANICI |", frappe.session.user)

    # Workspace erişimi
    ws = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    print("| WORKSPACE |", ws.name, "| for_user:", ws.for_user)
    bl = __import__("json").loads(ws.content)
    siralar = [b["data"].get("shortcut_name") for b in bl if b.get("type") == "shortcut"]
    print("| SHORTCUT SIRASI |", siralar)
    print("| AMBALAJ BLOĞU VAR MI |", "Ambalaj Stok" in siralar)

    # Kısayolun hedefi
    hedef = [s.link_to for s in ws.shortcuts if s.label == "Ambalaj Stok"]
    print("| KISAYOL HEDEFİ |", hedef)
    print("| RAPOR VAR MI |", frappe.db.exists("Report", "Ambalaj Stok Raporu"))

    # Rapor çalıştırma
    for ad in ("Ambalaj Stok Raporu", "Hammadde Stok Raporu"):
        r = run(report_name=ad, filters={}, ignore_prepared_report=True, are_default_filters=False)
        res = r.get("result") or []
        oz = [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])]
        print("| RAPOR |", ad, "| satır:", len(res), "| özet:", oz)

    # filtreler
    r2 = run(report_name="Ambalaj Stok Raporu", filters={"only_stock": 0}, ignore_prepared_report=True, are_default_filters=False)
    print("| ONLY_STOCK=0 | satır:", len(r2.get("result") or []))
    r3 = run(report_name="Ambalaj Stok Raporu", filters={"warehouse": "Yardımcı Malzeme - FURISAN"}, ignore_prepared_report=True, are_default_filters=False)
    print("| DEPO FİLTRESİ | satır:", len(r3.get("result") or []), "| toplam:", f"{sum((x.get('stock_value') or 0) for x in (r3.get('result') or []) if isinstance(x, dict)):,.2f}")

    frappe.set_user("Administrator")
    print()
    print("### ORİJİNAL RAPOR KONTROLÜ")
    o = frappe.db.sql("SELECT modified, disabled FROM `tabReport` WHERE name='Hammadde Stok Raporu'", as_dict=True)[0]
    print("| Hammadde Stok Raporu | modified:", o["modified"], "| disabled:", o["disabled"])
    a = frappe.db.sql("SELECT modified, disabled FROM `tabReport` WHERE name='Ambalaj Stok Raporu'", as_dict=True)[0]
    print("| Ambalaj Stok Raporu | modified:", a["modified"], "| disabled:", a["disabled"])
    return {}