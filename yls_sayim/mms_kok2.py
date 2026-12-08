# -*- coding: utf-8 -*-
"""MMŞ 0001 — Adım 2: SLE zinciri, reconciliation, BOM, üretim."""
import frappe


def execute():
    ITEM = "MMŞ 0001"

    # ---- Tüm SLE zinciri ----
    rows = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value, creation
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation
        """, (ITEM,), as_dict=True)
    print("| TOPLAM SLE |", len(rows))

    prev_w = {}
    sapmalar = []
    for r in rows:
        w = r["warehouse"]
        p = prev_w.get(w)
        if p is None:
            prev_w[w] = r
            continue
        q0 = float(p["qty_after_transaction"] or 0)
        sv0 = float(p["stock_value"] or 0)
        q = float(r["actual_qty"] or 0)
        svd = float(r["stock_value_difference"] or 0)
        rate_prev = (sv0 / q0) if q0 else None
        if rate_prev is not None and abs(rate_prev) > 0.0001:
            beklenen = q * rate_prev
            fark = svd - beklenen
            if abs(fark) > max(1.0, abs(beklenen) * 0.005):
                sapmalar.append({
                    "date": str(r["posting_date"]), "time": str(r["posting_time"])[:8],
                    "vt": r["voucher_type"], "vn": r["voucher_no"], "wh": w,
                    "q": q, "qat": float(r["qty_after_transaction"] or 0),
                    "prev_qat": q0, "prev_sv": sv0, "prev_rate": rate_prev,
                    "svd": svd, "beklenen": beklenen, "fark": fark,
                    "svd_rate": (abs(svd) / abs(q)) if q else None,
                    "val_rate": float(r["valuation_rate"] or 0),
                    "sv": float(r["stock_value"] or 0),
                })
        prev_w[w] = r

    print("| SAPMA SATIRI |", len(sapmalar))
    print()
    print("### SAPMALAR (ilk 40)")
    for s in sapmalar[:40]:
        print(f"| {s['date']} {s['time']} | {s['vt'][:14]} {s['vn']} | {s['wh'][:12]} | q:{s['q']:,.0f} | önceki rate:{s['prev_rate']:,.4f} | svd:{s['svd']:,.2f} | beklenen:{s['beklenen']:,.2f} | fark:{s['fark']:,.2f} | svd/br:{s['svd_rate']:,.4f} | yeni val:{s['val_rate']:,.4f}")

    # ---- 148.4 rate nereden? ----
    print()
    print("### valuation_rate veya incoming_rate ~148.40 OLAN GİRİŞLER")
    for r in frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, valuation_rate
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND actual_qty>0 AND docstatus=1 AND is_cancelled=0
          AND (ABS(incoming_rate-148.4019)<0.01 OR ABS(valuation_rate-148.4019)<0.01)
        ORDER BY posting_date LIMIT 10
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "| qty:", r["actual_qty"], "| in:", r["incoming_rate"], "| val:", r["valuation_rate"])

    # ---- Stock Reconciliation ----
    print()
    print("### STOCK RECONCILIATION SATIRLARI (MMŞ 0001)")
    for r in frappe.db.sql(
        """
        SELECT sr.name, sr.posting_date, sr.docstatus, sri.warehouse, sri.qty,
               sri.current_qty, sri.valuation_rate, sri.current_valuation_rate, sri.amount, sri.current_amount
        FROM `tabStock Reconciliation Item` sri JOIN `tabStock Reconciliation` sr ON sr.name=sri.parent
        WHERE sri.item_code=%s AND sr.docstatus=1 ORDER BY sr.posting_date
        """, (ITEM,), as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["warehouse"][:16], "| yeni qty:", r["qty"], "| mevcut qty:", r["current_qty"],
              "| yeni rate:", r["valuation_rate"], "| mevcut rate:", r["current_valuation_rate"], "| amount:", r["amount"], "| current_amount:", r["current_amount"])

    # ---- BOM ----
    print()
    print("### BOM LİSTESİ")
    boms = frappe.db.sql(
        "SELECT name, item, quantity, is_active, is_default, docstatus, total_cost, base_total_cost, operating_cost, raw_material_cost FROM `tabBOM` WHERE item=%s ORDER BY name",
        (ITEM,), as_dict=True)
    for b in boms:
        print("|", b["name"], "| qty:", b["quantity"], "| aktif:", b["is_active"], "| default:", b["is_default"], "| ds:", b["docstatus"],
              "| total_cost:", b["total_cost"], "| rm:", b["raw_material_cost"], "| op:", b["operating_cost"])

    print()
    print("### BOM KALEMLERİ")
    for b in boms:
        print("---", b["name"], "| qty:", b["quantity"])
        for it in frappe.db.sql(
            """
            SELECT item_code, item_name, qty, uom, rate, amount, stock_qty, stock_uom, conversion_factor
            FROM `tabBOM Item` WHERE parent=%s ORDER BY idx
            """, (b["name"],), as_dict=True):
            print(f"| {it['item_code']} | {(it['item_name'] or '')[:36]} | qty: {it['qty']} {it['uom']} | rate: {it['rate']} | amount: {it['amount']} | stq: {it['stock_qty']} {it['stock_uom']}")

    # ---- Üretim SE ----
    print()
    print("### SON 12 ÜRETİM (Manufacture, MMŞ 0001 hedef satırı)")
    ses = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, sed.qty mamul_qty, sed.amount mamul_amount,
               sed.valuation_rate mamul_rate, sed.warehouse hedef, se.total_incoming_value, se.total_outgoing_value,
               se.additional_costs
        FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code=%s AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date DESC, se.posting_time DESC LIMIT 12
        """, (ITEM,), as_dict=True)
    for r in ses:
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["name"], "| WO:", r["work_order"], "| qty:", r["mamul_qty"],
              "| mamul amount:", r["mamul_amount"], "| rate:", r["mamul_rate"], "| incoming:", r["total_incoming_value"], "| outgoing:", r["total_outgoing_value"], "| add:", r["additional_costs"])
    return {}