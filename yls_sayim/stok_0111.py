import frappe
from datetime import datetime

TARIH = "2026-11-01"
BITIS = TARIH + " 23:59:59"
BUGUN = "2026-11-09"


def execute():
    print("NOW|" + str(datetime.now()))
    print("KAPSAM|posting_date <= %s (gun sonu) | is_cancelled=0 | docstatus=1" % TARIH)

    # 1) Kalem + depo bazli bakiye (SLE qty_after_transaction / stock_value)
    balances = frappe.db.sql("""
        SELECT t.item_code, t.warehouse, t.qty_after_transaction AS qty, t.stock_value,
               t.valuation_rate, t.posting_date, t.posting_time, t.voucher_type, t.voucher_no
        FROM (
            SELECT sle.item_code, sle.warehouse, sle.qty_after_transaction, sle.stock_value,
                   sle.valuation_rate, sle.posting_date, sle.posting_time, sle.voucher_type,
                   sle.voucher_no,
                   ROW_NUMBER() OVER (PARTITION BY sle.item_code, sle.warehouse
                       ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC, sle.name DESC) rn
            FROM `tabStock Ledger Entry` sle
            WHERE sle.is_cancelled = 0 AND sle.docstatus = 1 AND sle.posting_date <= %s
        ) t
        WHERE t.rn = 1
        ORDER BY t.item_code, t.warehouse
    """, (TARIH,), as_dict=True)
    print("BAKIYE_SATIR|%s" % len(balances))

    # 2) Parti (batch) bazli bakiye - SABB uzerinden
    batches = frappe.db.sql("""
        SELECT sbe.item_code, sbe.warehouse, sbe.batch_no,
               SUM(CASE WHEN sbe.is_outward = 1 THEN -ABS(sbe.qty) ELSE ABS(sbe.qty) END) AS qty
        FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.is_cancelled = 0 AND sbe.posting_datetime <= %s
        GROUP BY sbe.item_code, sbe.warehouse, sbe.batch_no
        HAVING ABS(SUM(CASE WHEN sbe.is_outward = 1 THEN -ABS(sbe.qty) ELSE ABS(sbe.qty) END)) > 0.000001
        ORDER BY sbe.item_code, sbe.warehouse, sbe.batch_no
    """, (BITIS,), as_dict=True)
    print("PARTI_SATIR|%s" % len(batches))

    # 3) bugunku Bin (karsilastirma)
    bins = {}
    for b in frappe.db.sql("SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`",
                           as_dict=True):
        bins[(b.item_code, b.warehouse)] = b

    # kalem bilgileri
    codes = sorted(set([b.item_code for b in balances] + [b.item_code for b in batches]))
    items = {}
    for it in frappe.db.sql("""SELECT name, item_name, item_group, stock_uom, has_batch_no
                               FROM `tabItem` WHERE name IN %(c)s""", {"c": codes}, as_dict=True):
        items[it.name] = it
    print("KALEM|%s" % len(items))

    # 4) parti toplami vs bakiye kontrolu
    psum = {}
    for b in batches:
        k = (b.item_code, b.warehouse)
        psum[k] = (psum.get(k) or 0) + (b.qty or 0)
    uyumsuz = []
    for bal in balances:
        k = (bal.item_code, bal.warehouse)
        if abs((bal.qty or 0) - (psum.get(k) or 0)) > 0.01:
            uyumsuz.append((bal.item_code, bal.warehouse, bal.qty, psum.get(k)))
    print("PARTI_UYUMSUZ|%s" % len(uyumsuz))

    # 5) dokum
    for bal in balances:
        it = items.get(bal.item_code)
        b = bins.get((bal.item_code, bal.warehouse))
        durum = "SIFIR_DEGER" if ((bal.qty or 0) > 0 and abs(bal.stock_value or 0) < 0.005) else \
                ("NEGATIF" if (bal.qty or 0) < 0 else ("STOKSUZ" if abs(bal.qty or 0) < 0.000001 else "NORMAL"))
        print("BAL|%s|%s|%s|%s|%s|qty=%s|uom=%s|rate=%s|deger=%s|bugun_qty=%s|bugun_deger=%s|son=%s|%s|parti=%s" % (
            bal.item_code, (it.item_name if it else "?"), (it.item_group if it else "?"),
            bal.warehouse, durum, bal.qty, (it.stock_uom if it else ""), bal.valuation_rate,
            bal.stock_value, (b.actual_qty if b else "yok"), (b.stock_value if b else "yok"),
            "%s %s" % (bal.posting_date, str(bal.posting_time)[:8]), bal.voucher_no,
            round(psum.get((bal.item_code, bal.warehouse), 0), 3)))

    for bt in batches:
        print("BATCH|%s|%s|%s|qty=%s" % (bt.item_code, bt.warehouse, bt.batch_no, bt.qty))

    print("UYUMSUZ_DETAY|" + " ;; ".join("%s %s bakiye=%s parti=%s" % u for u in uyumsuz))
    return "OK"
