import frappe

CUT = "2026-09-25"


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TUM URUNLER: 121.6-122.6 kg tuketim (<=cut) ==")
    rows = frappe.db.sql("""
        SELECT t.item_code, t.s, t.n, i.item_name FROM (
            SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n FROM `tabStock Ledger Entry`
            WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= %(c)s GROUP BY item_code) t
        LEFT JOIN `tabItem` i ON i.name=t.item_code
        WHERE t.s BETWEEN -122.6 AND -121.6 ORDER BY ABS(t.s+122.1)""", {"c": CUT}, as_dict=True)
    for r in rows:
        print("HIT|", r.item_code, "|", r.s, "| n=", r.n, "|", r.item_name)
    if not rows:
        print("(tam eslesme yok)")

    print("== 1b) 119-126 aralik genel ==")
    rows = frappe.db.sql("""
        SELECT t.item_code, t.s, t.n, i.item_name FROM (
            SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n FROM `tabStock Ledger Entry`
            WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= %(c)s GROUP BY item_code) t
        LEFT JOIN `tabItem` i ON i.name=t.item_code
        WHERE t.s BETWEEN -126 AND -119 ORDER BY ABS(t.s+122.1) LIMIT 8""", {"c": CUT}, as_dict=True)
    for r in rows:
        print("NEAR|", r.item_code, "|", r.s, "|", r.item_name)

    print("== 2) ACIK REPOSTLAR ==")
    for r in frappe.db.sql("""SELECT name, item_code, status, creation FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True):
        print("OPEN_RP|", dict(r))

    print("== 3) AMB 0082 SON DURUM ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("BIN|", dict(r))
    for r in frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0082' ORDER BY name", as_dict=True):
        print("BATCH|", dict(r))

    print("== 4) YRD 0048 MUTABAKAT ==")
    tot = frappe.db.sql("""SELECT ROUND(SUM(-actual_qty),4) q, COUNT(*) n FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0 AND actual_qty<0 AND posting_date <= %s""", (CUT,), as_dict=True)[0]
    print("TOPLAM_25.09|", tot.q, "kg | fis=", tot.n)
    for r in frappe.db.sql("""SELECT LEFT(posting_date,7) ym, ROUND(SUM(-actual_qty),4) q FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0 AND actual_qty<0 AND posting_date <= %s
        GROUP BY ym""", (CUT,), as_dict=True):
        print("AY|", r.ym, "|", r.q, "kg")
    mml = frappe.db.sql("""SELECT COUNT(*) n, ROUND(SUM(-sle.actual_qty),4) q FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code='YRD 0048' AND sle.is_cancelled=0 AND sle.actual_qty<0
          AND sle.posting_date <= %s AND wo.production_item='MML 0006'""", (CUT,), as_dict=True)[0]
    print("MML0006_25.09|", mml.q, "kg | fis=", mml.n)
    rem = frappe.db.sql("SELECT ROUND(SUM(actual_qty),4) FROM `tabBin` WHERE item_code='YRD 0048'")[0][0]
    print("MEVCUT_GUNCEL|", float(rem), "kg")
    print("DONE|", frappe.utils.now())