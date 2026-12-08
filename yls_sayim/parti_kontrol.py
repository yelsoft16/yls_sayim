import frappe
from datetime import datetime

TARIH = "2026-11-01"
BITIS = TARIH + " 23:59:59"


def execute():
    print("NOW|" + str(datetime.now()))

    # SABB satirlari yalnizca GECERLI SLE'ye bagli olanlar
    b1 = frappe.db.sql("""
        SELECT sle.item_code, sle.warehouse, sbe.batch_no, SUM(sbe.qty) AS qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabStock Ledger Entry` sle ON sle.serial_and_batch_bundle = sbe.parent
        WHERE sle.is_cancelled = 0 AND sle.docstatus = 1 AND sbe.is_cancelled = 0
          AND sle.posting_date <= %s AND IFNULL(sbe.batch_no,'') <> ''
        GROUP BY sle.item_code, sle.warehouse, sbe.batch_no
    """, (TARIH,), as_dict=True)

    # eski usul: SLE.batch_no dolu olanlar
    b2 = frappe.db.sql("""
        SELECT item_code, warehouse, batch_no, SUM(actual_qty) AS qty
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1 AND posting_date <= %s
          AND IFNULL(batch_no,'') <> '' AND IFNULL(serial_and_batch_bundle,'') = ''
        GROUP BY item_code, warehouse, batch_no
    """, (TARIH,), as_dict=True)

    agg = {}
    for r in list(b1) + list(b2):
        k = (r.item_code, r.warehouse, r.batch_no)
        agg[k] = agg.get(k, 0) + (r.qty or 0)
    print("PARTI_SATIR|%s" % len([k for k, v in agg.items() if abs(v) > 0.000001]))
    print("SABB_GECERSIZ|%s" % frappe.db.sql("""
        SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.is_cancelled=0 AND NOT EXISTS (
            SELECT 1 FROM `tabStock Ledger Entry` sle
            WHERE sle.serial_and_batch_bundle = sbe.parent AND sle.is_cancelled=0 AND sle.docstatus=1)
    """)[0][0])

    balances = frappe.db.sql("""
        SELECT t.item_code, t.warehouse, t.qty_after_transaction AS qty
        FROM (
            SELECT sle.item_code, sle.warehouse, sle.qty_after_transaction,
                   ROW_NUMBER() OVER (PARTITION BY sle.item_code, sle.warehouse
                       ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC, sle.name DESC) rn
            FROM `tabStock Ledger Entry` sle
            WHERE sle.is_cancelled = 0 AND sle.docstatus = 1 AND sle.posting_date <= %s
        ) t WHERE t.rn = 1
    """, (TARIH,), as_dict=True)

    psum = {}
    for (ic, wh, bno), q in agg.items():
        psum[(ic, wh)] = psum.get((ic, wh), 0) + q

    uyum = 0
    uyumsuz = []
    for bal in balances:
        k = (bal.item_code, bal.warehouse)
        fark = (bal.qty or 0) - psum.get(k, 0)
        if abs(fark) <= 0.01:
            uyum += 1
        else:
            uyumsuz.append("%s|%s|bakiye=%s|parti=%s|fark=%s" % (bal.item_code, bal.warehouse, bal.qty,
                                                                 round(psum.get(k, 0), 4), round(fark, 4)))
    print("UYUM|%s|UYUMSUZ|%s" % (uyum, len(uyumsuz)))
    for u in uyumsuz:
        print("FARK|" + u)
    return "OK"
