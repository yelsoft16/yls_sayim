# -*- coding: utf-8 -*-
"""Bileşen güncel değerleri, alış fiyatları, satış fiyatı, repost kontrolü."""
import frappe


def execute():
    print("### BİLEŞEN GÜNCEL STOK DEĞERİ (tüm depolar)")
    comps = ["AMB 0057", "AMB 0075", "HME 0003", "YHM 0001", "YHM 0004", "HM SU", "YRD 0059", "YRD 0061", "YRD 0013"]
    for c in comps:
        r = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) q, IFNULL(SUM(stock_value),0) v FROM tabBin WHERE item_code=%s", c, as_dict=True)[0]
        vr = (r["v"] / r["q"]) if r["q"] else 0
        print("|", c, "| stok:", round(r["q"], 3), "| değer:", round(r["v"], 2), "| VR:", round(vr, 4))

    print()
    print("### SON ONAYLI ALIŞ FİYATLARI (PI)")
    for c in comps:
        rows = frappe.db.sql("""
            SELECT p.name, p.posting_date, i.rate, i.qty, p.supplier
            FROM `tabPurchase Invoice` p JOIN `tabPurchase Invoice Item` i ON i.parent=p.name
            WHERE p.docstatus=1 AND i.item_code=%s ORDER BY p.posting_date DESC, p.creation DESC LIMIT 2
        """, c, as_dict=True)
        print("|", c, "|", [(x["name"], str(x["posting_date"]), x["rate"], x["qty"]) for x in rows] or "alış yok")

    print()
    print("### MME 0007 SATIŞ FİYATLARI (son 5)")
    for r in frappe.db.sql("""
        SELECT p.name, p.posting_date, i.rate, i.qty, p.customer
        FROM `tabSales Invoice` p JOIN `tabSales Invoice Item` i ON i.parent=p.name
        WHERE p.docstatus=1 AND i.item_code='MME 0007' ORDER BY p.posting_date DESC LIMIT 5
    """, as_dict=True):
        print("|", r["name"], "|", r["posting_date"], "| rate:", r["rate"], "| qty:", r["qty"], "|", r["customer"])

    print()
    print("### REPOST ITEM VALUATION (MME 0007)")
    rows = frappe.db.sql("""
        SELECT name, posting_date, docstatus, status FROM `tabRepost Item Valuation`
        WHERE item_code='MME 0007' ORDER BY creation DESC LIMIT 10
    """, as_dict=True)
    print("|", rows or "kayıt yok")

    print()
    print("### BOM KULLANIMI / WORK ORDER (MME 0007)")
    print("| WO:", frappe.db.sql("SELECT name, docstatus, qty, produced_qty FROM `tabWork Order` WHERE production_item='MME 0007' LIMIT 10", as_dict=True))

    print()
    print("### MME 0007 ITEM ALANLARI")
    print("|", frappe.db.get_value("Item", "MME 0007", ["valuation_rate", "last_purchase_rate", "standard_rate", "opening_stock", "valuation_method", "has_batch_no", "shelf_life_in_days"], as_dict=True))

    print()
    print("### AMB 0057 / AMB 0075 STOK VE HAREKET")
    for c in ("AMB 0057", "AMB 0075"):
        r = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) q, IFNULL(SUM(stock_value),0) v FROM tabBin WHERE item_code=%s", c, as_dict=True)[0]
        print("|", c, "| stok:", r["q"], "| değer:", round(r["v"], 2))
        for s in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, valuation_rate
                                  FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
                                  ORDER BY posting_date DESC LIMIT 3""", c, as_dict=True):
            print("|   ", s["posting_date"], s["voucher_type"], s["voucher_no"], s["actual_qty"], s["incoming_rate"], s["valuation_rate"])
    return {}