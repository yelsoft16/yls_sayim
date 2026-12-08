import frappe
from collections import defaultdict

ITEM = "YRD 0048"
CUT = "2026-09-25"


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) ITEM & BATCH KAYITLARI ==")
    it = frappe.db.get_value("Item", ITEM, ["item_name", "stock_uom", "has_batch_no"], as_dict=True)
    print("ITEM|", it)
    print("BATCH_KARTLARI|", frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item=%s", ITEM, as_dict=True))

    print()
    print("== 2) SABB/SBE (YRD 0048) - parti bazli ==")
    rows = frappe.db.sql("""
        SELECT sabb.voucher_no vn, sabb.voucher_type vt, sabb.docstatus ds, se.posting_date pd,
               sbe.batch_no, sbe.qty, sbe.is_outward
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        LEFT JOIN `tabStock Entry` se ON se.name=sabb.voucher_no AND sabb.voucher_type='Stock Entry'
        WHERE sbe.item_code=%s AND sabb.docstatus=1
          AND IFNULL(sabb.is_cancelled,0)=0 AND IFNULL(sbe.is_cancelled,0)=0
        ORDER BY se.posting_date, sabb.creation""", (ITEM,), as_dict=True)
    print("SBE_N|", len(rows))
    pb = defaultdict(lambda: {"n": 0, "q": 0.0})
    for r in rows:
        pb[r.batch_no or "(yok)"]["n"] += 1
        pb[r.batch_no or "(yok)"]["q"] += float(r.qty)
    for k, v in pb.items():
        print("PBY|", k, "| n=", v["n"], "| net kg=", round(v["q"], 4))

    print()
    print("== 3) SBE <= 25.09 (negatif) ==")
    cut_rows = [r for r in rows if str(r.pd) <= CUT and float(r.qty) < 0]
    print("SBE_CUT| n=", len(cut_rows), "| toplam=", round(sum(float(r.qty) for r in cut_rows), 4))
    pbc = defaultdict(float)
    for r in cut_rows:
        pbc[r.batch_no or "(yok)"] += float(r.qty)
    for k, v in sorted(pbc.items()):
        print("SBE_BATCH_CUT|", k, "|", round(v, 4))

    print()
    print("== 4) SLE tutarlilik (kontrol) ==")
    a = frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0", (ITEM,))[0]
    allr = frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s", (ITEM,))[0]
    can = frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=1", (ITEM,))[0]
    last = frappe.db.sql("""SELECT posting_date, qty_after_transaction, actual_qty, voucher_no
        FROM `tabStock Ledger Entry` WHERE item_code=%s
        ORDER BY posting_date DESC, creation DESC LIMIT 1""", (ITEM,), as_dict=True)
    print("SLE| aktif n/q:", a, "| TUM n/q:", allr, "| iptal n/q:", can)
    print("SLE_LAST|", last)

    print()
    nm = {r.name: r.item_name for r in frappe.db.sql("SELECT name, item_name FROM `tabItem`", as_dict=True)}

    print()
    print("== 5) TARAMA: 25.09'a kadar tuketimi ~122.1 kg olan urunler (+-3) ==")
    cand = frappe.db.sql("""
        SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= %(cut)s
        GROUP BY item_code
        HAVING s BETWEEN -125.1 AND -119.1
        ORDER BY ABS(s + 122.1)""", {"cut": CUT}, as_dict=True)
    for r in cand:
        print("CAND|", r.item_code, "|", r.s, "| n=", r.n, "|", nm.get(r.item_code, "?"))
    if not cand:
        print("(122.1 +- 3 kg araliginda urun yok)")

    print()
    print("== 6) En yakin 15 urun (100-150 kg araligi) ==")
    for r in frappe.db.sql("""
        SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= %(cut)s
        GROUP BY item_code
        HAVING s BETWEEN -150 AND -100
        ORDER BY ABS(s + 122.1) LIMIT 15""", {"cut": CUT}, as_dict=True):
        print("NEAR|", r.item_code, "|", r.s, "| n=", r.n, "|", nm.get(r.item_code, "?"))

    print("DONE|", frappe.utils.now())