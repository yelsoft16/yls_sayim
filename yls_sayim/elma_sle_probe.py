import frappe

B3 = ["MME 0001-2026/168/6", "MME 0003-2026/173/1", "MME 0003-2026/208-4"]
V = ["MAT-STE-2026-00092", "MAT-STE-2026-00104", "MAT-STE-2026-00109", "MAT-STE-2026-00503"]


def execute():
    print("== SLE dogrudan (tum durumlar) ==")
    for b in B3:
        rows = frappe.db.sql("""
            SELECT sle.name, sle.voucher_no, sle.posting_date, sle.actual_qty, sle.is_cancelled,
                   sle.batch_no, sle.warehouse, sle.docstatus
            FROM `tabStock Ledger Entry` sle
            WHERE sle.item_code IN ('MME 0001','MME 0003') AND sle.batch_no=%s
            ORDER BY sle.posting_date""", b, as_dict=True)
        print(f"-- {b}: {len(rows)} SLE satiri")
        for r in rows[-12:]:
            print("   ", r.posting_date, r.voucher_no, "q=", r.actual_qty, "canc=", r.is_cancelled, "ds=", r.docstatus, r.warehouse)

    print()
    print("== SBE satirlari (bu fişlerden) ==")
    for v in V:
        rows = frappe.db.sql("""
            SELECT sbe.batch_no, sbe.qty, sbe.is_outward, sbe.is_cancelled, sabb.name bundle,
                   sabb.docstatus, sabb.is_cancelled sbb_c
            FROM `tabSerial and Batch Entry` sbe
            JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
            WHERE sabb.voucher_no=%s AND sbe.item_code IN ('MME 0001','MME 0003')
            ORDER BY sbe.idx""", v, as_dict=True)
        print(f"-- {v}: {len(rows)} SBE")
        for r in rows:
            print("   ", r.bundle, r.batch_no, "q=", r.qty, "out=", r.is_outward, "sbe_c=", r.is_cancelled, "sbb=", r.docstatus, r.sbb_c)

    print()
    print("== bu fişlerin SLE'si var mi (Stock Entry) ==")
    for v in V:
        n = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
            WHERE voucher_no=%s AND voucher_type='Stock Entry'""", v)[0][0]
        nc = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
            WHERE voucher_no=%s AND voucher_type='Stock Entry' AND is_cancelled=1""", v)[0][0]
        print(" ", v, "| SLE:", n, "| iptalli:", nc)

    print()
    print("== 168/6 icin SLE batch kontrol (fiş bazli) ==")
    rows = frappe.db.sql("""
        SELECT sle.voucher_no, sle.actual_qty, sle.is_cancelled, sle.batch_no,
               sed.batch_no sed_batch, sed.serial_and_batch_bundle
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry Detail` sed ON sed.parent=sle.voucher_no AND sed.name=sle.voucher_detail_no
        WHERE sle.voucher_type='Stock Entry' AND sle.item_code='MME 0001'
          AND sle.posting_date BETWEEN '2026-06-17' AND '2026-06-25'
        ORDER BY sle.posting_date, sle.creation""", as_dict=True)
    for r in rows[:40]:
        print("   ", r.voucher_no, "q=", r.actual_qty, "canc=", r.is_cancelled, "| sle.batch=", r.batch_no, "| sed.batch=", r.sed_batch, "| bundle=", r.serial_and_batch_bundle)
    print("TOPLAM|", len(rows))
    print("DONE")