import frappe

KOD = "HMA 0001"


def execute():
    print("NOW|", frappe.utils.now())
    print("== PARTI KARTLARI ==")
    for r in frappe.db.sql("""SELECT name, batch_qty, creation FROM tabBatch
        WHERE item=%s ORDER BY creation""", KOD, as_dict=True):
        print("BATCH|", dict(r))
    print("== SABB (tum HMA 0001) ==")
    for r in frappe.db.sql("""SELECT sabb.voucher_type, sabb.voucher_no, sabb.docstatus,
        sbe.batch_no, sbe.qty, sbe.is_outward, sabb.creation
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s ORDER BY sabb.creation""", KOD, as_dict=True):
        print("SABB|", dict(r))
    print("== IADE PR'LERIN SATIR DETAYI ==")
    for r in frappe.db.sql("""SELECT pr.name, pr.posting_date, pri.qty, pri.warehouse, pri.batch_no,
        pri.use_serial_batch_fields, pri.serial_and_batch_bundle
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code=%s AND pr.is_return=1 AND pr.docstatus=1 ORDER BY pr.posting_date""", KOD, as_dict=True):
        print("IADE|", dict(r))
    print("== ORIJINAL PR'LERIN SABB DURUMU ==")
    for r in frappe.db.sql("""SELECT pr.name, pr.posting_date, pr.is_return, pri.qty, pri.batch_no,
        pri.use_serial_batch_fields, pri.serial_and_batch_bundle
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code=%s AND pr.docstatus=1 ORDER BY pr.posting_date""", KOD, as_dict=True):
        print("PR|", dict(r))
    print("DONE|", frappe.utils.now())