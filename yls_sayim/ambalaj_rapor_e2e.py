# -*- coding: utf-8 -*-
"""Ambalaj Stok Raporu — uçtan uca test (query_report.run)."""
import frappe

SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/ambalaj_stok_report_script.py"
AD = "Ambalaj Stok Raporu"


def execute():
    d = frappe.get_doc("Report", AD)
    d.report_script = open(SCRIPT).read()
    d.save(ignore_permissions=True)
    frappe.db.commit()
    print("| GÜNCEL |", d.name, "| standard:", d.is_standard, "| type:", d.report_type)

    from frappe.desk.query_report import run
    r = run(report_name=AD, filters={"only_stock": 1}, ignore_prepared_report=True, are_default_filters=False)
    print("| KOLONLAR |", [c["label"] for c in r.get("columns", [])])
    print("| SATIR |", len(r.get("result", [])))
    print("| ÖZET |", [(s.get("label"), s.get("value")) for s in (r.get("summary") or [])])
    tot = sum((x.get("stock_value") or 0) for x in r.get("result", []) if isinstance(x, dict))
    print("| UÇTAN UCA TOPLAM |", f"{tot:,.2f}")

    # sadece stoklu kapalı
    r2 = run(report_name=AD, filters={"only_stock": 0}, ignore_prepared_report=True, are_default_filters=False)
    print("| ONLY_STOCK=0 SATIR |", len(r2.get("result", [])))
    print("| ONLY_STOCK=0 ÖZET |", [(s.get("label"), s.get("value")) for s in (r2.get("summary") or [])])

    # depo
    r3 = run(report_name=AD, filters={"only_stock": 1, "warehouse": "Sevkiyat - FURISAN"}, ignore_prepared_report=True, are_default_filters=False)
    print("| SEVKİYAT | satır:", len(r3.get("result", [])), "| toplam:", f"{sum((x.get('stock_value') or 0) for x in r3.get('result', []) if isinstance(x, dict)):,.2f}")
    return {}