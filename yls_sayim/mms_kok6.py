# -*- coding: utf-8 -*-
"""MMŞ 0001 — Adım 6: temiz MA simülasyonu, anormal rate'ler, benchmarklar."""
import frappe


def execute():
    ITEM = "MMŞ 0001"

    rows = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation
        """, (ITEM,), as_dict=True)

    # --- Sevkiyat temiz MA simülasyonu
    q = 0.0
    v = 0.0
    for r in rows:
        if not str(r["warehouse"]).startswith("Sevkiyat"):
            continue
        aq = float(r["actual_qty"] or 0)
        if aq > 0:
            inc = float(r["incoming_rate"] or 0)
            v += aq * inc
            q += aq
        else:
            if q > 0.0001:
                rate = v / q
                v -= abs(aq) * rate
                q -= abs(aq)
            else:
                q += aq
    print("| TEMİZ MA SİMÜLASYONU | qty:", f"{q:,.0f}", "| value:", f"{v:,.2f}", "| rate:", f"{(v / q if q else 0):,.6f}")
    print("| GERÇEK BIN | qty: 53,642 | value: 8,691,041.3309 | rate: 162.019338035")

    # --- Tüm üretimlerin ağırlıklı ortalaması
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(sed.qty) q, SUM(sed.amount) a
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse!=''
        """, (ITEM,), as_dict=True)[0]
    print("| ÜRETİM TOPLAM |", int(r["n"]), "fiş | qty:", f"{float(r['q'] or 0):,.0f}", "| value:", f"{float(r['a'] or 0):,.2f}",
          "| ağırlıklı ort:", f"{float(r['a'] or 0) / float(r['q'] or 1):,.6f}")

    # --- Anormal üretim rate'leri
    print()
    print("### ANORMAL ÜRETİM RATE'LERİ")
    for x in frappe.db.sql(
        """
        SELECT se.name, se.posting_date, sed.qty, sed.amount, sed.valuation_rate
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND sed.item_code=%s AND sed.t_warehouse!='' AND sed.t_warehouse IS NOT NULL
          AND (sed.valuation_rate > 1000 OR sed.valuation_rate < 100)
        ORDER BY se.posting_date
        """, (ITEM,), as_dict=True):
        print("|", x["posting_date"], "|", x["name"], "| qty:", x["qty"], "| amount:", x["amount"], "| rate:", x["valuation_rate"])

    # --- Çıkış rate dağılımı (tutar bazında)
    print()
    print("### ÇIKIŞLARIN FİYAT DAĞILIMI (miktar bazında)")
    from collections import defaultdict
    dist = defaultdict(lambda: {"n": 0, "q": 0.0, "v": 0.0})
    for r in rows:
        if float(r["actual_qty"] or 0) < 0:
            k = round(abs(float(r["stock_value_difference"] or 0)) / abs(float(r["actual_qty"])), 4)
            dist[k]["n"] += 1
            dist[k]["q"] += abs(float(r["actual_qty"]))
            dist[k]["v"] += abs(float(r["stock_value_difference"] or 0))
    for k in sorted(dist, key=lambda x: -dist[x]["q"]):
        d = dist[k]
        print(f"| {k:,.4f} | satır:{d['n']} | qty:{d['q']:,.0f} | değer:{d['v']:,.2f}")

    # --- Toplam giriş/çıkış miktar
    gin_q = sum(float(r["actual_qty"] or 0) for r in rows if float(r["actual_qty"] or 0) > 0 and str(r["warehouse"]).startswith("Sevkiyat"))
    gout_q = sum(abs(float(r["actual_qty"] or 0)) for r in rows if float(r["actual_qty"] or 0) < 0 and str(r["warehouse"]).startswith("Sevkiyat"))
    print()
    print("| SEVKİYAT GİRİŞ QTY |", f"{gin_q:,.0f}", "| ÇIKIŞ QTY |", f"{gout_q:,.0f}")

    # --- Son üretimdeki hammaddelerin maliyet etkisi
    print()
    print("### SON ÜRETİM MALİYET DAĞILIMI (MAT-STE-2026-00457, 1.809 adet)")
    tot = 0.0
    for x in frappe.db.sql(
        """
        SELECT item_code, item_name, qty, uom, basic_rate, basic_amount FROM `tabStock Entry Detail`
        WHERE parent='MAT-STE-2026-00457' AND IFNULL(s_warehouse,'')!='' ORDER BY basic_amount DESC
        """, as_dict=True):
        amt = float(x["basic_amount"] or 0)
        tot += amt
        print(f"| {x['item_code']} | {(x['item_name'] or '')[:30]} | {x['qty']} {x['uom']} | rate:{float(x['basic_rate'] or 0):,.4f} | amt:{amt:,.2f} | birim etki:{amt / 1809:,.4f}")
    print("| TOPLAM |", f"{tot:,.2f}", "| birim:", f"{tot / 1809:,.4f}")
    return {}