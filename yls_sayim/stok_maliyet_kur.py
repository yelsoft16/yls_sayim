# -*- coding: utf-8 -*-
"""Güncel Stok Raporu kurulum + doğrulama."""
import frappe
from frappe.desk.query_report import run

AD = "Güncel Stok Miktarı ve Birim Maliyet Raporu"
SCRIPT = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/stok_maliyet_report_script.py"
JS = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/stok_maliyet_report.js"

ROLES = ["System Manager", "Accounts Manager", "Accounts User", "Stock Manager", "Stock User",
         "Item Manager", "Sales Manager", "Sales User", "Purchase User", "Purchase Manager",
         "Manufacturing Manager", "Manufacturing User", "Desk User"]


def execute():
    frappe.set_user("Administrator")
    if frappe.db.exists("Report", AD):
        d = frappe.get_doc("Report", AD)
        yeni = False
    else:
        d = frappe.get_doc({"doctype": "Report", "report_name": AD, "ref_doctype": "Item",
                            "report_type": "Script Report", "is_standard": "No", "module": "Stock",
                            "add_total_row": 0, "disabled": 0})
        yeni = True
    d.report_script = open(SCRIPT).read()
    d.javascript = open(JS).read()
    d.roles = []
    for r in ROLES:
        d.append("roles", {"role": r})
    if yeni:
        d.insert(ignore_permissions=True)
        print("| OLUŞTURULDU |", d.name)
    else:
        d.save(ignore_permissions=True)
        print("| GÜNCELLENDİ |", d.name)

    frappe.set_user("emrah@furisan.com")
    r1 = run(report_name=AD, filters={"view": "Depo Bazında", "only_stock": 1},
             ignore_prepared_report=True, are_default_filters=False)
    r2 = run(report_name=AD, filters={"view": "Ürün Bazında", "only_stock": 1},
             ignore_prepared_report=True, are_default_filters=False)
    s1 = {x["label"]: x["value"] for x in (r1.get("report_summary") or [])}
    d1 = r1.get("result") or []
    d2 = r2.get("result") or []
    print("| DEPO görünüm | satır:", len(d1), "| toplam:", sum(x["stock_value"] for x in d1))
    print("| ÜRÜN görünüm | satır:", len(d2), "| toplam:", sum(x["stock_value"] for x in d2))
    print("| KARTLAR |", s1)
    print("| negatif satırlar |", [(x["item_code"], x["warehouse"], x["qty"]) for x in d1 if x["qty"] < 0])
    print("| notlu satır |", len([x for x in d1 if x["note"]]))

    # --- doğrulama: Bin vs son SLE
    print()
    print("### BIN ↔ SON SLE KONTROLÜ")
    bad = frappe.db.sql("""
        SELECT b.item_code, b.warehouse, b.actual_qty, s.qa
        FROM tabBin b
        LEFT JOIN (
            SELECT item_code, warehouse, qty_after_transaction qa,
                   ROW_NUMBER() OVER (PARTITION BY item_code, warehouse ORDER BY posting_date DESC, posting_time DESC, creation DESC) rn
            FROM `tabStock Ledger Entry` WHERE is_cancelled=0
        ) s ON s.item_code=b.item_code AND s.warehouse=b.warehouse AND s.rn=1
        WHERE ABS(IFNULL(s.qa,0) - b.actual_qty) > 0.0001
        LIMIT 10
    """, as_dict=True)
    print("| uyumsuz:", bad or "YOK")

    print()
    print("### ADET/KG KARIŞMASI")
    print("| birim dağılımı:", frappe.db.sql("""SELECT i.stock_uom, COUNT(DISTINCT b.item_code) n FROM tabBin b JOIN tabItem i ON i.name=b.item_code
        WHERE b.actual_qty<>0 GROUP BY i.stock_uom ORDER BY n DESC""", as_dict=True))

    print()
    print("### İLK 10 (ürün görünüm)")
    for x in d2[:10]:
        print("|", x["item_code"], "|", x["item_name"][:40], "|", x["qty"], x["uom"], "| vr:", x["valuation_rate"],
              "| değer:", x["stock_value"], "| son alım:", x["last_rate"], x["last_date"])

    frappe.set_user("Administrator")
    return {}