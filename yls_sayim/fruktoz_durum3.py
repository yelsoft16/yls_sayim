import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== B1) Parti YHM 0004-2026/6 ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, expiry_date, manufacturing_date, disabled
               FROM `tabBatch` WHERE name='YHM 0004-2026/6'""", as_dict=True):
        print("  ", r)

    print("== B2) Bu partinin tüm SABB hareketleri ==")
    for r in frappe.db.sql(
            """SELECT sabb.voucher_type, sabb.voucher_no, sabb.docstatus,
                      sabb.type_of_transaction, sbe.qty, sbe.warehouse
               FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
               WHERE sbe.batch_no='YHM 0004-2026/6'
               ORDER BY sabb.creation""", as_dict=True):
        print("  ", r)

    print("== B3) YHM 0004 tüm partiler ==")
    for r in frappe.db.sql(
            """SELECT name, batch_qty FROM `tabBatch` WHERE item='YHM 0004' ORDER BY creation""",
            as_dict=True):
        print("  ", r)

    print("== B4) Voucher detayları 00736 / 00737 / 00738 ==")
    for v in ["MAT-STE-2026-00736", "MAT-STE-2026-00737", "MAT-STE-2026-00738"]:
        h = frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, purpose, work_order, owner, creation
               FROM `tabStock Entry` WHERE name=%s""", v, as_dict=True)
        print("  H|", h)
        for it in frappe.db.sql(
                """SELECT idx, item_code, qty, basic_rate, amount, s_warehouse, t_warehouse
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", v, as_dict=True):
            print("   IT|", it)
        for r in frappe.db.sql(
                """SELECT sbe.batch_no, sbe.qty, sbe.warehouse
                   FROM `tabSerial and Batch Entry` sbe
                   JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
                   WHERE sabb.voucher_no=%s""", v, as_dict=True):
            print("   SBB|", r)

    print("== B5) ayse@furisan.com aktivitesi (son 24h) ==")
    for r in frappe.db.sql(
            """SELECT ref_doctype, docname, creation FROM `tabVersion`
               WHERE owner='ayse@furisan.com' AND creation >= '2026-10-01 18:00:00'
               ORDER BY creation DESC LIMIT 80""", as_dict=True):
        print("  V|", r)

    print("== B6) YHM 0004 açık taslak RECO/SE ==")
    for r in frappe.db.sql(
            """SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation
               FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE c.item_code='YHM 0004' AND p.docstatus=0""", as_dict=True):
        print("  RECO_DRAFT|", r)
    for r in frappe.db.sql(
            """SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation
               FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code='YHM 0004' AND p.docstatus=0""", as_dict=True):
        print("  SE_DRAFT|", r)

    print("== B7) BOM toplam: 8009'lu satır sayısı ==")
    print("  ", frappe.db.sql(
        """SELECT COUNT(*) n, COUNT(DISTINCT bi.parent) nb
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1 AND ABS(COALESCE(bi.rate,0)-8009) < 1""",
        as_dict=True))
    print("  ", frappe.db.sql(
        """SELECT COUNT(*) n, COUNT(DISTINCT bi.parent) nb
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1 AND ABS(COALESCE(bi.rate,0)-29) < 1""",
        as_dict=True))