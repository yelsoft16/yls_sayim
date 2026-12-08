# -*- coding: utf-8 -*-
"""Ambalaj Stok Raporu — script güncelle + doğrula."""
import frappe

SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/ambalaj_stok_report_script.py"
AD = "Ambalaj Stok Raporu"


def execute():
    d = frappe.get_doc("Report", AD)
    yeni = open(SCRIPT).read()
    if d.report_script != yeni:
        d.report_script = yeni
        d.save(ignore_permissions=True)
        frappe.db.commit()
        print("| SCRIPT GÜNCELLENDİ")
    else:
        print("| SCRIPT AYNI")

    ns = {"frappe": frappe, "__": lambda x: x}
    exec(compile(d.report_script, AD, "exec"), ns)
    cols, rows, _m, _c, summary = ns["execute"]({"only_stock": 1})
    print("| SATIR |", len(rows))
    print("| ÖZET |", [(s["label"], s["value"]) for s in summary])
    tot = sum(r["stock_value"] for r in rows)
    print("| SATIR TOPLAM |", f"{tot:,.2f}", "| ÖZET TOPLAM |", f"{summary[1]['value']:,.2f}", "| FARK |", f"{tot - summary[1]['value']:,.2f}")
    neg = [r for r in rows if r["qty"] < 0]
    print("| NEGATİF |", len(neg))
    for r in neg:
        print("|   ", r["item_code"], "|", r["item_name"][:40], "| qty:", r["qty"], "| rate:", r["valuation_rate"], "| value:", r["stock_value"])

    # Bin karşılaştırma: rapor toplamı vs AMBALAJ Bin toplamı
    b = frappe.db.sql(
        """
        SELECT IFNULL(SUM(b.actual_qty * 0), 0) dummy, IFNULL(SUM(b.stock_value), 0) sv
        FROM `tabBin` b JOIN `tabItem` i ON i.name = b.item_code
        WHERE i.disabled = 0 AND i.is_stock_item = 1
          AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
        """, as_dict=True)[0]
    print("| BIN TOPLAM |", f"{float(b['sv']):,.2f}")

    # stoksuz sayısı (disabled hariç)
    z = frappe.db.sql(
        """
        SELECT COUNT(*) n FROM (
          SELECT i.name, IFNULL(SUM(b.actual_qty),0) q
          FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
          WHERE i.disabled=0 AND i.is_stock_item=1
            AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ')
          GROUP BY i.name
        ) x WHERE x.q = 0
        """, as_dict=True)[0]
    print("| STOKSUZ (hesap) |", z["n"])

    # depo filtresi kontrol
    _c, r2, _m, _c2, s2 = ns["execute"]({"only_stock": 1, "warehouse": "Yardımcı Malzeme - FURISAN"})
    print("| DEPO TEST | satır:", len(r2), "| toplam:", f"{sum(x['stock_value'] for x in r2):,.2f}")

    # son alım fiyatı örnekleri
    print("| SON ALIM ÖRNEK |")
    for code in ("AMB 0001", "AMB 00019", "AMB 00020", "AMB 00037", "AMB 00075"):
        rr = [x for x in rows if x["item_code"] == code]
        if rr:
            x = rr[0]
            print("|  ", code, "| val rate:", x["valuation_rate"], "| son alım:", x["last_purchase_rate"])
    return {}