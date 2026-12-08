import frappe


def execute():
    # 1) SABB qty isaret kurali
    print("--- SABB ORNEK (MMI 0001) ---")
    for r in frappe.db.sql("""
        SELECT sbe.parent, sbe.batch_no, sbe.qty, sbe.is_outward, sbe.posting_datetime,
               sbe.voucher_type, sbe.voucher_no
        FROM `tabSerial and Batch Entry` sbe
        WHERE sbe.item_code='MMİ 0001'
        ORDER BY sbe.posting_datetime LIMIT 40
    """, as_dict=True):
        print("SBE|%s|%s|qty=%s|out=%s|%s|%s|%s" % (r.parent, r.batch_no, r.qty, r.is_outward,
                                                  r.posting_datetime, r.voucher_type, r.voucher_no))

    print("--- SLE ORNEK (MMI 0001) ---")
    for r in frappe.db.sql("""
        SELECT name, posting_date, posting_time, actual_qty, qty_after_transaction, batch_no,
               serial_and_batch_bundle, voucher_type, voucher_no
        FROM `tabStock Ledger Entry`
        WHERE item_code='MMİ 0001' AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time LIMIT 30
    """, as_dict=True):
        print("SLE|%s|%s %s|qty=%s|qoh=%s|batch=%s|sabb=%s|%s|%s" % (
            r.name, r.posting_date, r.posting_time, r.actual_qty, r.qty_after_transaction,
            r.batch_no, r.serial_and_batch_bundle, r.voucher_type, r.voucher_no))

    # 2) SLE batch_no dolu olan satir sayisi (eski usul)
    for kod in ("MMİ 0001", "AMB 00017", "MME 0001", "MMV 0001-1"):
        a = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
                             WHERE item_code=%s AND IFNULL(batch_no,'')<>'' AND is_cancelled=0 AND docstatus=1""", (kod,))[0][0]
        b = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
                             WHERE item_code=%s AND IFNULL(serial_and_batch_bundle,'')<>'' AND is_cancelled=0 AND docstatus=1""", (kod,))[0][0]
        c = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
                             WHERE item_code=%s AND IFNULL(batch_no,'')='' AND IFNULL(serial_and_batch_bundle,'')=''
                               AND is_cancelled=0 AND docstatus=1""", (kod,))[0][0]
        print("MEKANIZMA|%s|batch_no_dolu=%s|sabb=%s|ikisi_de_bos=%s" % (kod, a, b, c))

    # 3) posting_datetime bos olan SABB var mi
    print("SABB_POSTDT_NULL|%s" % frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE posting_datetime IS NULL""")[0][0])
    print("SABB_TOPLAM|%s" % frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry`""")[0][0])
    return "OK"
