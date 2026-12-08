import frappe
from datetime import datetime

TARIH = "2026-11-01"
BUGUN = "2026-11-09"


def execute():
    print("NOW|" + str(datetime.now()))
    print("KAPSAM|stok bakiyesi %s gun sonu | Bin karsilastirma %s" % (TARIH, BUGUN))

    balances = frappe.db.sql("""
        SELECT t.item_code, t.warehouse, t.qty_after_transaction AS qty, t.stock_value,
               t.valuation_rate, t.posting_date, t.posting_time, t.voucher_type, t.voucher_no
        FROM (
            SELECT sle.item_code, sle.warehouse, sle.qty_after_transaction, sle.stock_value,
                   sle.valuation_rate, sle.posting_date, sle.posting_time, sle.voucher_type, sle.voucher_no,
                   ROW_NUMBER() OVER (PARTITION BY sle.item_code, sle.warehouse
                       ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC, sle.name DESC) rn
            FROM `tabStock Ledger Entry` sle
            WHERE sle.is_cancelled = 0 AND sle.docstatus = 1 AND sle.posting_date <= %s
        ) t
        WHERE t.rn = 1 AND ABS(t.qty_after_transaction) > 0.000001
        ORDER BY t.item_code, t.warehouse
    """, (TARIH,), as_dict=True)

    batch = {}
    for r in frappe.db.sql("""
        SELECT sle.item_code, sle.warehouse, sbe.batch_no, SUM(sbe.qty) AS qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Ledger Entry` sle ON sle.serial_and_batch_bundle = sbe.parent
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sbe.is_cancelled=0
          AND sle.posting_date <= %s AND IFNULL(sbe.batch_no,'') <> ''
        GROUP BY sle.item_code, sle.warehouse, sbe.batch_no
    """, (TARIH,), as_dict=True):
        batch.setdefault((r.item_code, r.warehouse), []).append((r.batch_no, r.qty or 0))
    for r in frappe.db.sql("""
        SELECT item_code, warehouse, batch_no, SUM(actual_qty) AS qty
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date <= %s
          AND IFNULL(batch_no,'') <> '' AND IFNULL(serial_and_batch_bundle,'') = ''
        GROUP BY item_code, warehouse, batch_no
    """, (TARIH,), as_dict=True):
        batch.setdefault((r.item_code, r.warehouse), []).append((r.batch_no, r.qty or 0))

    bins = {}
    for b in frappe.db.sql("SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`",
                           as_dict=True):
        bins[(b.item_code, b.warehouse)] = b

    codes = sorted(set(b.item_code for b in balances))
    items = {}
    for it in frappe.db.sql("""SELECT name, item_name, item_group, stock_uom, has_batch_no
                               FROM `tabItem` WHERE name IN %(c)s""", {"c": codes}, as_dict=True):
        items[it.name] = it

    print("BAL_SATIR|%s" % len(balances))
    for bal in balances:
        it = items.get(bal.item_code) or frappe._dict()
        bl = batch.get((bal.item_code, bal.warehouse), [])
        bl = [(b, q) for b, q in bl if abs(q) > 0.000001]
        bl.sort(key=lambda x: -abs(x[1]))
        deger = bal.stock_value or 0
        qty = bal.qty or 0
        if qty < 0:
            durum = "NEGATIF"
        elif abs(deger) < 0.005:
            durum = "SIFIR_DEGER"
        else:
            durum = "NORMAL"
        bn = bins.get((bal.item_code, bal.warehouse))
        print("BAL|%s|%s|%s|%s|%s|%s|qty=%s|uom=%s|rate=%s|deger=%s|parti=%s|bugun_qty=%s|bugun_deger=%s|son=%s|%s" % (
            bal.item_code, it.get("item_name", ""), it.get("item_group", ""), it.get("has_batch_no", 0),
            bal.warehouse, durum, qty, it.get("stock_uom", ""), round(bal.valuation_rate or 0, 6),
            round(deger, 4), len(bl), (round(bn.actual_qty, 4) if bn else "yok"),
            (round(bn.stock_value, 2) if bn else "yok"),
            "%s %s" % (bal.posting_date, str(bal.posting_time)[:8]), bal.voucher_no))
        for bno, bq in bl:
            print("P|%s|%s|%s|%s|%s|%s" % (bal.item_code, bal.warehouse, bno, round(bq, 6),
                                          round(bal.valuation_rate or 0, 6), durum))
    return "OK"
