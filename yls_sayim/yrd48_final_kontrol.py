import frappe

CUT = "2026-09-25"
YRD48 = "YRD 0048"
AMB82 = "AMB 0082"


def execute():
    print("NOW|", frappe.utils.now())

    print("== H) UC YRD KALEMI FINAL ==")
    for r in frappe.db.sql("SELECT name, has_batch_no, disabled FROM `tabItem` WHERE name IN ('YRD 0055','YRD 0032','YRD 0056') ORDER BY name", as_dict=True):
        print("HB|", dict(r))

    print("== A) YRD 0048 AYLIK NET ==")
    for r in frappe.db.sql("""SELECT LEFT(posting_date,7) ym, ROUND(SUM(actual_qty),4) net, COUNT(*) n
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        GROUP BY ym ORDER BY ym""", (YRD48,), as_dict=True):
        print("AY|", r.ym, "| net=", r.net, "| n=", r.n)

    print("== A2) AYLIK TUKETIM ==")
    for r in frappe.db.sql("""SELECT LEFT(posting_date,7) ym, ROUND(SUM(-actual_qty),4) used, COUNT(*) n
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0
        GROUP BY ym ORDER BY ym""", (YRD48,), as_dict=True):
        print("AYU|", r.ym, "| kullanim=", r.used, "| n=", r.n)

    print("== B) URUN BAZLI <= CUT ==")
    for r in frappe.db.sql("""SELECT wo.production_item pi, ROUND(SUM(-sle.actual_qty),4) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code=%s AND sle.is_cancelled=0 AND sle.actual_qty<0 AND sle.posting_date <= %s
        GROUP BY wo.production_item ORDER BY q DESC""", (YRD48, CUT), as_dict=True):
        print("P|", r.pi, "|", r.q, "| n=", r.n)

    print("== C) URUN BAZLI > CUT ==")
    for r in frappe.db.sql("""SELECT wo.production_item pi, ROUND(SUM(-sle.actual_qty),4) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code=%s AND sle.is_cancelled=0 AND sle.actual_qty<0 AND sle.posting_date > %s
        GROUP BY wo.production_item ORDER BY q DESC""", (YRD48, CUT), as_dict=True):
        print("P>|", r.pi, "|", r.q, "| n=", r.n)

    for lbl, cond in (("RAW<=", "<="), ("RAW>", ">")):
        r = frappe.db.sql(f"""SELECT ROUND(SUM(-actual_qty),4) q, COUNT(*) n FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0 AND posting_date {cond} %s""",
            (YRD48, CUT), as_dict=True)[0]
        print(f"{lbl}|", r.q, "| n=", r.n)

    print("== D) MML 0006 detay ==")
    tot = 0.0
    n = 0
    for r in frappe.db.sql("""SELECT se.name sn, se.posting_date pd,
            SUM(CASE WHEN d.item_code='MML 0006' AND d.t_warehouse!='' THEN d.qty ELSE 0 END) outq,
            SUM(CASE WHEN d.item_code='YRD 0048' THEN -d.qty ELSE 0 END) aviq
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.stock_entry_type='Manufacture' AND se.posting_date <= %s
          AND se.name IN (SELECT DISTINCT parent FROM `tabStock Entry Detail` WHERE item_code='MML 0006' AND t_warehouse!='')
        GROUP BY se.name ORDER BY se.posting_date""", (CUT,), as_dict=True):
        tot += float(r.aviq or 0)
        n += 1
        print("MF|", r.pd, "|", r.sn, "|", float(r.outq or 0), "kova | avicel=", float(r.aviq or 0))
    print("MML_TOPLAM|", round(tot, 4), "| fis=", n)

    print("== E) 119-126 kg tarama (<=cut) ==")
    for r in frappe.db.sql("""SELECT t.item_code, t.s, t.n FROM (
        SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= %s GROUP BY item_code) t
        WHERE t.s BETWEEN -126 AND -119 ORDER BY ABS(t.s + 122.1)""", (CUT,), as_dict=True):
        print("CAND|", r.item_code, "|", r.s, "| n=", r.n)

    print("== F) AMB 0082 ==")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", (AMB82,), as_dict=True):
        print("BIN|", dict(r))
    for r in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", (AMB82,), as_dict=True):
        print("BATCH|", dict(r))
    for r in frappe.db.sql("SELECT name, status FROM `tabRepost Item Valuation` WHERE item_code=%s ORDER BY creation DESC LIMIT 4", (AMB82,), as_dict=True):
        print("RP|", dict(r))
    for r in frappe.db.sql("SELECT name, docstatus, status, posting_date, creation FROM `tabPurchase Receipt` WHERE name='MAT-PRE-2026-00212'", as_dict=True):
        print("PR212|", dict(r))
    for r in frappe.db.sql("SELECT item_code, qty, rate, amount, valuation_rate FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00212'", as_dict=True):
        print("PR212D|", dict(r))
    for r in frappe.db.sql("SELECT voucher_no, incoming_rate, valuation_rate, stock_value_difference FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-PRE-2026-00212' AND item_code=%s AND is_cancelled=0", (AMB82,), as_dict=True):
        print("PR212SLE|", dict(r))

    print("== G) YRD 0048 GUNCEL ==")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", (YRD48,), as_dict=True):
        print("BIN48|", dict(r))
    for r in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", (YRD48,), as_dict=True):
        print("B48|", dict(r))
    for r in frappe.db.sql("""SELECT posting_date, voucher_no, ROUND(SUM(actual_qty),4) q FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND actual_qty>0 AND posting_date > %s
        GROUP BY voucher_no, posting_date ORDER BY posting_date""", (YRD48, CUT), as_dict=True):
        print("GIRIS>|", dict(r))
    print("DONE|", frappe.utils.now())