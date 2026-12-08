import frappe

CUT = "2026-09-25"
ITEM = "YRD 0048"


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) BOM: YRD 0048 icerenler ==")
    for r in frappe.db.sql("""
        SELECT b.item, b.name bn, bi.qty, bi.uom, bi.stock_qty, b.quantity bq,
               b.docstatus ds, b.is_active act
        FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
        WHERE bi.item_code=%(i)s ORDER BY b.item, b.creation""", {"i": ITEM}, as_dict=True):
        print(f"BOM| {r.item} | {r.bn} | qty={r.qty} {r.uom} | stock_qty={r.stock_qty}"
              f" | base={r.bq} | ds={r.ds} act={r.act}")

    print()
    print("== 2) MML 0006 uretim fisleri <= 25.09 (AVICEL tuketimli olanlar) ==")
    rows = frappe.db.sql("""
        SELECT se.name, se.posting_date, se.work_order,
               SUM(CASE WHEN d.item_code='MML 0006' AND d.t_warehouse != '' THEN d.qty ELSE 0 END) out_q,
               SUM(CASE WHEN d.item_code='YRD 0048' THEN d.qty ELSE 0 END) avi_q
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.stock_entry_type='Manufacture' AND se.posting_date <= %(c)s
          AND se.name IN (SELECT DISTINCT parent FROM `tabStock Entry Detail`
                          WHERE item_code='MML 0006' AND t_warehouse != '')
        GROUP BY se.name ORDER BY se.posting_date""", {"c": CUT}, as_dict=True)
    tot_out = tot_avi = 0.0
    for r in rows:
        tot_out += float(r.out_q or 0)
        tot_avi += float(r.avi_q or 0)
        print(f"MF| {r.posting_date} | {r.name} | WO={r.work_order}"
              f" | uretim={float(r.out_q or 0):g} kova | avicel={float(r.avi_q or 0):g} kg")
    print(f"MML0006<=CUT| uretim={tot_out:g} kova | fiili_avicel={tot_avi:g} kg")
    if tot_out:
        print(f"ORT_ORAN| {tot_avi / tot_out:.6f} kg/kova")

    print()
    print("== 3) MML 0006 TUM uretim <= 25.09 (avicelsiz dahil) ==")
    allf = frappe.db.sql("""
        SELECT se.name, se.posting_date,
               SUM(CASE WHEN d.item_code='MML 0006' AND d.t_warehouse != '' THEN d.qty ELSE 0 END) out_q
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.stock_entry_type='Manufacture' AND se.posting_date <= %(c)s
          AND se.name IN (SELECT DISTINCT parent FROM `tabStock Entry Detail`
                          WHERE item_code='MML 0006' AND t_warehouse != '')
        GROUP BY se.name ORDER BY se.posting_date""", {"c": CUT}, as_dict=True)
    t = sum(float(x.out_q or 0) for x in allf)
    print(f"MML0006_TOPLAM_URETIM| {t:g} kova | fis={len(allf)}")

    print()
    print("== 4) URUN BAZLI: fiili avicel (<=25.09) ==")
    for r in frappe.db.sql("""
        SELECT wo.production_item pi, ROUND(SUM(-sle.actual_qty),4) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code='YRD 0048' AND sle.is_cancelled=0 AND sle.actual_qty<0
          AND sle.posting_date <= %(c)s
        GROUP BY wo.production_item ORDER BY q DESC""", {"c": CUT}, as_dict=True):
        print(f"FIILI| {r.pi} | {r.q} | n={r.n}")

    print()
    print("== 5) URUN BAZLI: uretim adedi <=25.09 ==")
    for r in frappe.db.sql("""
        SELECT d.item_code ic, SUM(d.qty) q
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.stock_entry_type='Manufacture' AND se.posting_date <= %(c)s
          AND d.t_warehouse != '' AND d.item_code IN
              ('MML 0006','MME 0013','MMD 0026','MMD 0024','MMD 0012','MMD 0027','MMD 0016','MMD 0020','MMV 0016')
        GROUP BY d.item_code ORDER BY q DESC""", {"c": CUT}, as_dict=True):
        print(f"URETIM| {r.ic} | {float(r.q):g} kova")

    print()
    print("== 6) REPOST durumu (AMB 0082 ve genel) ==")
    for r in frappe.db.sql("""SELECT name, status, item_code, voucher_no, creation FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True):
        print("RP_OPEN|", dict(r))

    print("DONE|", frappe.utils.now())