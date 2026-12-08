# -*- coding: utf-8 -*-
"""Ambalaj Stok Raporu oluştur (Hammadde Stok Raporu kopyası)."""
import frappe

SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/ambalaj_stok_report_script.py"
JS = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/ambalaj_stok_report.js"
AD = "Ambalaj Stok Raporu"


def execute():
    if frappe.db.exists("Report", AD):
        print("| ZATEN VAR |", AD)
        doc = frappe.get_doc("Report", AD)
    else:
        src = frappe.get_doc("Report", "Hammadde Stok Raporu")
        report_script = open(SCRIPT).read()
        js = open(JS).read()
        doc = frappe.get_doc({
            "doctype": "Report",
            "report_name": AD,
            "ref_doctype": "Item",
            "report_type": "Script Report",
            "is_standard": "No",
            "module": "Stock",
            "letter_head": src.letter_head,
            "add_total_row": 0,
            "disabled": 0,
            "report_script": report_script,
            "javascript": js,
        })
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print("| OLUŞTURULDU |", doc.name)

    # doğrulama: raporu çalıştır
    d = frappe.get_doc("Report", AD)
    ns = {"frappe": frappe, "__": lambda x: x}
    exec(compile(d.report_script, AD, "exec"), ns)
    cols, rows, _m, _c, summary = ns["execute"]({"only_stock": 1})
    print("| KOLON |", [c["label"] for c in cols])
    print("| SATIR |", len(rows))
    print("| ÖZET |", [(s["label"], s["value"]) for s in summary])
    tot = sum(r["stock_value"] for r in rows)
    print("| SATIR TOPLAM DEĞER |", f"{tot:,.2f}")
    neg = [r for r in rows if r["qty"] < 0]
    print("| NEGATİF |", len(neg))
    for r in neg:
        print("|   ", r["item_code"], r["item_name"][:36], r["qty"], r["valuation_rate"], r["stock_value"])
    lpr = [r for r in rows if r["last_purchase_rate"]]
    print("| SON ALIM FİYATI DOLU |", len(lpr), "/", len(rows))
    print("| İLK 5 |")
    for r in rows[:5]:
        print("|", r["item_code"], "|", (r["item_name"] or "")[:40], "|", r["item_group"], "|", r["stock_uom"], "|", r["qty"], "|", r["valuation_rate"], "|", r["stock_value"], "|", r["last_purchase_rate"])

    # sadece stoklu kapalı → tümü
    cols2, rows2, _m2, _c2, s2 = ns["execute"]({"only_stock": 0})
    print()
    print("| ONLY_STOCK=0 SATIR |", len(rows2), "| ÖZET |", [(x["label"], x["value"]) for x in s2])

    # depo filtresi testi
    for wh in ("Sevkiyat - FURISAN", "Yardımcı Malzeme - FURISAN"):
        _c3, r3, _m3, _c4, s3 = ns["execute"]({"only_stock": 1, "warehouse": wh})
        print("| DEPO |", wh, "| satır:", len(r3), "| toplam:", f"{sum(x['stock_value'] for x in r3):,.2f}")

    # grup kontrolü: AMBALAJ dışı var mı?
    bad = [r for r in rows2 if r["item_group"] != "AMBALAJ"]
    print("| AMBALAJ DIŞI SATIR |", len(bad))
    return {}