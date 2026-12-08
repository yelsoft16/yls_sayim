import frappe

ITEM = "YRD 0048"
CUT = "2026-09-25"


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) URUN BAZLI YRD 0048 CIKIS (<=25.09) ==")
    rows = frappe.db.sql("""
        SELECT IFNULL(wo.production_item, '(WO yok)') p, ROUND(SUM(sle.actual_qty), 6) q, COUNT(*) n,
               MIN(sle.posting_date) d1, MAX(sle.posting_date) d2
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type = 'Stock Entry'
        LEFT JOIN `tabWork Order` wo ON wo.name = se.work_order
        WHERE sle.item_code = %s AND sle.is_cancelled = 0 AND sle.actual_qty < 0 AND sle.posting_date <= %s
        GROUP BY p ORDER BY q""", (ITEM, CUT), as_dict=True)
    pnames = {r.name: r.item_name for r in frappe.db.sql("SELECT name, item_name FROM `tabItem`", as_dict=True)}
    tot = 0.0
    for r in rows:
        tot += float(r.q)
        print("P|", r.p, "|", pnames.get(r.p, "?"), "|", r.q, "kg | n=", r.n,
              "|", str(r.d1), "->", str(r.d2))
    print("TOPLAM_SLE|", round(tot, 6))

    print("== 2) PARTI BAZLI SBE (<=25.09) ==")
    tb = 0.0
    for r in frappe.db.sql("""
        SELECT sbe.batch_no b, ROUND(SUM(sbe.qty), 6) q, COUNT(*) n
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
        JOIN `tabStock Entry` se ON se.name = sabb.voucher_no
        WHERE sbe.item_code = %s AND sabb.docstatus = 1
          AND IFNULL(sabb.is_cancelled, 0) = 0 AND IFNULL(sbe.is_cancelled, 0) = 0
          AND sbe.qty < 0 AND se.posting_date <= %s
        GROUP BY sbe.batch_no ORDER BY q""", (ITEM, CUT), as_dict=True):
        tb += float(r.q)
        print("B|", r.b, "|", r.q, "kg | n=", r.n)
    print("TOPLAM_SBE|", round(tb, 6))

    print("== 3) TARAMA: cikis toplami ~122.1 olan kalemler ==")
    found = False
    try:
        for r in frappe.db.sql("""
            SELECT item_code, s, n FROM (
                SELECT item_code, ROUND(SUM(actual_qty), 4) s, COUNT(*) n
                FROM `tabStock Ledger Entry`
                WHERE is_cancelled = 0 AND actual_qty < 0 AND posting_date <= %(cut)s
                GROUP BY item_code
            ) t WHERE s BETWEEN -124.1 AND -120.1 ORDER BY ABS(s + 122.1) LIMIT 20""",
                {"cut": CUT}, as_dict=True):
            found = True
            print("T|", r.item_code, "|", r.s, "|", pnames.get(r.item_code, "?"), "| n=", r.n)
    except Exception as e:
        print("TARAMA_HATA|", repr(e)[:300])
    if not found:
        print("(122.1 civarinda cikis toplami olan kalem yok)")

    print("== 4) GIRIS toplami ~122.1 ==")
    found = False
    try:
        for r in frappe.db.sql("""
            SELECT item_code, s, n FROM (
                SELECT item_code, ROUND(SUM(actual_qty), 4) s, COUNT(*) n
                FROM `tabStock Ledger Entry`
                WHERE is_cancelled = 0 AND actual_qty > 0 AND posting_date <= %(cut)s
                GROUP BY item_code
            ) t WHERE s BETWEEN 120.1 AND 124.1 ORDER BY ABS(s - 122.1) LIMIT 20""",
                {"cut": CUT}, as_dict=True):
            found = True
            print("TG|", r.item_code, "|", r.s, "|", pnames.get(r.item_code, "?"), "| n=", r.n)
    except Exception as e:
        print("TARAMA_HATA|", repr(e)[:300])
    if not found:
        print("(giris tarafinda da yok)")

    print("== 5) YRD 0048 GUNCEL ==")
    print("BIN|", [dict(x) for x in frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", ITEM, as_dict=True)])
    print("BATCH|", [dict(x) for x in frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", ITEM, as_dict=True)])

    print("== 6) MML 0006 / MME 0013 OZEL ==")
    for prod in ("MML 0006", "MME 0013"):
        r = frappe.db.sql("""
            SELECT ROUND(SUM(sle.actual_qty), 6) q, COUNT(*) n
            FROM `tabStock Ledger Entry` sle
            JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type = 'Stock Entry'
            JOIN `tabWork Order` wo ON wo.name = se.work_order
            WHERE sle.item_code = %s AND sle.is_cancelled = 0 AND sle.actual_qty < 0
              AND sle.posting_date <= %s AND wo.production_item = %s""", (ITEM, CUT, prod), as_dict=True)
        print("PROD|", prod, "|", r[0].q if r else None, "| n=", r[0].n if r else None)

    print("== 7) BOM SATIRLARI (YRD 0048 iceren) ==")
    try:
        for r in frappe.db.sql("""
            SELECT b.name bname, b.item bitem, b.docstatus ds, b.is_active act, b.quantity bq,
                   bi.idx, bi.qty, bi.uom
            FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name = bi.parent
            WHERE bi.item_code = %s ORDER BY b.item, b.name""", (ITEM,), as_dict=True):
            print("BOM|", dict(r))
    except Exception as e:
        print("BOM_HATA|", repr(e)[:300])

    print("== 8) REPOST KUYRUGU (acik) ==")
    for r in frappe.db.sql("""SELECT name, status, item_code FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued', 'In Progress') ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("RP|", dict(r))
    print("RP_OPEN_N|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])

    print("== 9) MAT-PRE-2026-00212 (yeni AMB 0082 girisi) ==")
    try:
        for r in frappe.db.sql("""SELECT item_code, qty, rate, valuation_rate FROM `tabPurchase Receipt Item`
            WHERE parent='MAT-PRE-2026-00212' AND item_code='AMB 0082'""", as_dict=True):
            print("PRDET|", dict(r))
    except Exception as e:
        print("PR_HATA|", repr(e)[:200])

    print("DONE|", frappe.utils.now())