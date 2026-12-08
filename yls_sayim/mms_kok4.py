# -*- coding: utf-8 -*-
"""MMŞ 0001 — Adım 4: zincir başlangıcı, değer köprüsü, yan ürün."""
import frappe


def execute():
    ITEM = "MMŞ 0001"

    print("### İLK 40 SLE (kronolojik)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
               qty_after_transaction, incoming_rate, valuation_rate, stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation LIMIT 40
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"][:14], r["voucher_no"], "|", r["warehouse"][:10],
              "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"], "| in:", f"{float(r['incoming_rate'] or 0):,.4f}",
              "| val:", f"{float(r['valuation_rate'] or 0):,.4f}", "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}", "| sv:", f"{float(r['stock_value'] or 0):,.2f}")

    print()
    print("### DEĞER KÖPRÜSÜ (Sevkiyat deposu)")
    rows = frappe.db.sql(
        """
        SELECT actual_qty, stock_value_difference, stock_value FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND warehouse LIKE 'Sevkiyat%%' AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation
        """, (ITEM,), as_dict=True)
    gin = sum(float(r["stock_value_difference"] or 0) for r in rows if float(r["actual_qty"] or 0) > 0)
    gout = sum(float(r["stock_value_difference"] or 0) for r in rows if float(r["actual_qty"] or 0) < 0)
    print("| giriş değeri:", f"{gin:,.2f}", "| çıkış değeri:", f"{gout:,.2f}", "| net:", f"{gin + gout:,.2f}")
    print("| güncel sv:", rows[-1]["stock_value"] if rows else None, "| qat:", rows[-1]["qty_after_transaction"] if rows else None)
    print("| satır:", len(rows))

    print()
    print("### 01.07.2026 RECO-00077 SLE SATIRLARI")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction,
               incoming_rate, valuation_rate, stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND voucher_no='MAT-RECO-2026-00077'
        ORDER BY creation
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"],
              "| in:", r["incoming_rate"], "| val:", r["valuation_rate"], "| svd:", r["stock_value_difference"], "| sv:", r["stock_value"])

    print()
    print("### 08.05.2026 RECO-00006 (AÇILIŞ) SLE")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty_after_transaction,
               incoming_rate, valuation_rate, stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND voucher_no='MAT-RECO-2026-00006'
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"], "| in:", r["incoming_rate"], "| val:", r["valuation_rate"], "| svd:", r["stock_value_difference"], "| sv:", r["stock_value"])

    print()
    print("### YMŞ 0001 PARÇA ŞEFTALİ — BIN")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='YMŞ 0001'", as_dict=True):
        print("|", r["warehouse"], "| qty:", r["actual_qty"], "| value:", r["stock_value"], "| rate:", r["valuation_rate"])

    print()
    print("### SON 5 ÜRETİM AĞIRLIKLI ORTALAMA")
    ses = frappe.db.sql(
        """
        SELECT se.name, sed.qty, sed.amount FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse!=''
        ORDER BY se.posting_date DESC, se.posting_time DESC LIMIT 5
        """, (ITEM,), as_dict=True)
    q = sum(float(x["qty"] or 0) for x in ses)
    a = sum(float(x["amount"] or 0) for x in ses)
    print("| qty:", q, "| amount:", f"{a:,.2f}", "| ağırlıklı ort:", f"{a / q:,.4f}")

    print()
    print("### ÜRETİM SAYISI / TARİH ARALIĞI")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n, MIN(se.posting_date) d1, MAX(se.posting_date) d2, SUM(sed.qty) q, SUM(sed.amount) a
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse!=''
        """, (ITEM,), as_dict=True)[0]
    print("|", r["n"], "üretim |", r["d1"], "->", r["d2"], "| toplam qty:", r["q"], "| toplam amount:", f"{float(r['a'] or 0):,.2f}")
    return {}