import json

import frappe


def execute():
    from frappe.utils import now
    print(f"| NOW | {now()}")
    res = json.load(open("/tmp/bin_sle_rootcause.json"))

    # A) 00007 kayıtlarında act=0 vs act!=0 — batch ayrımı doğrula
    rows = frappe.db.sql(
        """
        SELECT sle.item_code, i.has_batch_no,
               MAX(CASE WHEN ABS(sle.actual_qty) <= 0.0001 THEN 1 ELSE 0 END) herhangi_act0
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabItem` i ON i.name = sle.item_code
        WHERE sle.voucher_no IN ('MAT-RECO-2026-00006','MAT-RECO-2026-00007')
          AND sle.is_cancelled=0 AND sle.docstatus=1
        GROUP BY sle.item_code, i.has_batch_no
        """, as_dict=True)
    from collections import Counter
    c = Counter((r["has_batch_no"] or 0, r["herhangi_act0"]) for r in rows)
    print(f"| 00006/00007 DAGILIM (batch, act0_var): {dict(c)}")

    # B) Mismatch'lerin kaçı 00006/00007 kırığı
    n67 = sum(1 for mm in res["mismatches"] if mm["first_break"] and mm["first_break"]["vn"] in ("MAT-RECO-2026-00006", "MAT-RECO-2026-00007"))
    print(f"| MISMATCH_00067 | {n67}/{len(res['mismatches'])}")

    # C) 00007'de act!=0 olan satır örneği (batch'li) + act0 satır örneği
    for pat in ("AND ABS(sle.actual_qty) > 0.0001", "AND ABS(sle.actual_qty) <= 0.0001"):
        rows = frappe.db.sql(
            f"""
            SELECT sle.item_code, i.has_batch_no, sle.actual_qty, sle.qty_after_transaction,
                   sle.serial_and_batch_bundle, sle.creation
            FROM `tabStock Ledger Entry` sle
            LEFT JOIN `tabItem` i ON i.name = sle.item_code
            WHERE sle.voucher_no='MAT-RECO-2026-00007' AND sle.is_cancelled=0 AND sle.docstatus=1 {pat}
            ORDER BY sle.item_code LIMIT 6
            """, as_dict=True)
        print(f"| ORNEK | {'ACT!=0' if '>' in pat else 'ACT=0'}:")
        for r in rows:
            print(f"|   {r['item_code']} | batch={r['has_batch_no']} | act={r['actual_qty']} | qat={r['qty_after_transaction']} | sabb={str(r['serial_and_batch_bundle'] or '-')[:22]} |")

    # D) RIV: 01-05 Haziran arası
    riv = frappe.db.sql(
        """
        SELECT name, posting_date, status, item_code, warehouse, creation
        FROM `tabRepost Item Valuation`
        WHERE creation BETWEEN '2026-06-01' AND '2026-06-05 23:59:59'
        ORDER BY creation
        """, as_dict=True)
    print(f"| RIV_HAZIRAN_BASI | {len(riv)}")
    for r in riv[:20]:
        print(f"|   {r['name']} | post={r['posting_date']} | {r['status']} | {str(r['item_code'])[:14]} | {str(r['warehouse'])[:18]} | cr={str(r['creation'])[:19]}")

    # E) HM SU 00030 SLE satırı tam detay + recalculate_rate
    hm = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, creation, modified, modified_by, actual_qty,
               qty_after_transaction, recalculate_rate, is_adjustment_entry, valuation_rate,
               stock_value_difference, voucher_detail_no, is_cancelled, docstatus
        FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-RECO-2026-00030'
        """, as_dict=True)
    for r in hm:
        print(f"| HM30_SLE | {dict((k, str(v)) for k, v in r.items())}")

    # F) 00030 Stock Reconciliation Item satırı
    it = frappe.db.sql(
        "SELECT name, item_code, warehouse, current_qty, qty, current_valuation_rate, valuation_rate, amount_difference FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00030'",
        as_dict=True)
    for r in it:
        print(f"| HM30_ITEM | {dict((k, str(v)) for k, v in r.items())}")

    # G) AMB 0075: 00008 (iptal) + 00008-1 (amendment) durumu
    for vno in ("MAT-RECO-2026-00008", "MAT-RECO-2026-00008-1"):
        d = frappe.db.sql("SELECT name, docstatus, amended_from, posting_date, creation, modified, modified_by FROM `tabStock Reconciliation` WHERE name=%s", vno, as_dict=True)
        if d:
            print(f"| DOC75 | {vno} | ds={d[0]['docstatus']} | amended_from={d[0]['amended_from']} | cr={str(d[0]['creation'])[:19]} | mod={str(d[0]['modified'])[:19]} | by={d[0]['modified_by']}")
        sle = frappe.db.sql(
            "SELECT COUNT(*) n, SUM(CASE WHEN is_cancelled=1 THEN 1 ELSE 0 END) nc, SUM(actual_qty) sq FROM `tabStock Ledger Entry` WHERE voucher_no=%s AND item_code='AMB 0075'",
            vno, as_dict=True)[0]
        print(f"| DOC75_SLE | {vno} | n={sle['n']} | iptal={sle['nc']} | sum={sle['sq']}")

    # H) AMB 0020 tam zincir (ilk 12 + kırık civarı)
    ch = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction, is_cancelled, docstatus, serial_and_batch_bundle
        FROM `tabStock Ledger Entry` WHERE item_code='AMB 0020'
        ORDER BY posting_date, posting_time, creation
        """, as_dict=True)
    print(f"| AMB0020_CHAIN | {len(ch)} satır")
    for r in ch[:12]:
        print(f"|   {r['posting_date']} | {r['voucher_type'][:12]} {r['voucher_no']} | act={r['actual_qty']} | qat={r['qty_after_transaction']} | ipt={r['is_cancelled']} | sabb={str(r['serial_and_batch_bundle'] or '-')[:20]}")

    # I) MMA 0001 zincir başı + negatif tarih
    ch2 = frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code='MMA 0001' AND warehouse='Sevkiyat - FURISAN'
        ORDER BY posting_date, posting_time, creation LIMIT 14
        """, as_dict=True)
    print(f"| MMA0001_CHAIN_BASI:")
    for r in ch2:
        print(f"|   {r['posting_date']} | {r['voucher_type'][:12]} {r['voucher_no']} | act={r['actual_qty']} | qat={r['qty_after_transaction']} | ipt={r['is_cancelled']}")

    # J) SABB 08.05 üretimi
    sabb = frappe.db.sql("SELECT COUNT(*) c FROM `tabSerial and Batch Bundle` WHERE DATE(creation)='2026-05-08'", as_dict=True)[0]["c"]
    print(f"| SABB_MAYIS8 | {sabb}")

    # K) 00071 (AMB 0082 Uretim Depo) detay
    it71 = frappe.db.sql(
        "SELECT item_code, warehouse, current_qty, qty FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00071'", as_dict=True)
    for r in it71:
        print(f"| RECO71_ITEM | {dict((k, str(v)) for k, v in r.items())}")
    s71 = frappe.db.sql(
        "SELECT actual_qty, qty_after_transaction, is_cancelled FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-RECO-2026-00071' AND item_code='AMB 0082'", as_dict=True)
    for r in s71:
        print(f"| RECO71_SLE | act={r['actual_qty']} | qat={r['qty_after_transaction']} | ipt={r['is_cancelled']}")

    # L) Ambalaj farklı 75 kalemin ilk-kırık doc tipi dağılımı
    vc = Counter(mm["first_break"]["vt"] for mm in res["mismatches"] if mm["first_break"])
    print(f"| FIRST_BREAK_TIP | {dict(vc)}")
    return {}