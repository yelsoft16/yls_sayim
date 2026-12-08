import frappe

KODLAR = ["YRD 0055", "YRD 0032", "YRD 0056"]


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) 3 ITEM DURUM ==")
    for k in KODLAR:
        it = frappe.db.get_value("Item", k, ["item_name", "stock_uom", "has_batch_no", "has_serial_no",
                                              "disabled", "item_group", "is_stock_item"], as_dict=True)
        print("ITEM|", k, "|", dict(it) if it else "!! YOK")
        if not it:
            continue
        for b in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
            FROM `tabBin` WHERE item_code=%s""", k, as_dict=True):
            print("  BIN|", dict(b))
        print("  SAYIM| SLE_N=", frappe.db.sql("SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE item_code=%s", k)[0][0],
              "| BATCH_N=", frappe.db.sql("SELECT COUNT(*) FROM `tabBatch` WHERE item=%s", k)[0][0],
              "| SBE_N=", frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE item_code=%s", k)[0][0])

    print()
    print("== B) MAT-PRE-2026-00210 (TASLAK) satirlari ==")
    hdr = frappe.db.get_value("Purchase Receipt", "MAT-PRE-2026-00210",
                              ["supplier", "posting_date", "docstatus", "status"], as_dict=True)
    print("HDR|", dict(hdr) if hdr else "YOK")
    for r in frappe.db.sql("""SELECT idx, item_code, qty, rate, warehouse, batch_no
        FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00210' ORDER BY idx""", as_dict=True):
        print("  SATIR|", dict(r))

    print()
    print("== C) MAT-PRE-2026-00212 + AMB 0082 guncel ==")
    hdr2 = frappe.db.get_value("Purchase Receipt", "MAT-PRE-2026-00212",
                               ["supplier", "posting_date", "docstatus", "status"], as_dict=True)
    print("HDR2|", dict(hdr2) if hdr2 else "YOK")
    for r in frappe.db.sql("""SELECT idx, item_code, qty, rate, warehouse, batch_no
        FROM `tabPurchase Receipt Item` WHERE parent='MAT-PRE-2026-00212' ORDER BY idx""", as_dict=True):
        print("  212|", dict(r))
    for r in frappe.db.sql("""SELECT name, voucher_no, docstatus, is_cancelled, creation
        FROM `tabSerial and Batch Bundle` WHERE name='SABB-00006519'""", as_dict=True):
        print("  SABB19|", dict(r))
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code='AMB 0082'""", as_dict=True):
        print("  AMB82_BIN|", dict(r))
    for r in frappe.db.sql("""SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0082'""", as_dict=True):
        print("  AMB82_BATCH|", dict(r))

    print()
    print("== D) 122.1 IZI ==")
    for r in frappe.db.sql("""SELECT * FROM (
        SELECT item_code, ROUND(SUM(actual_qty),4) s, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND actual_qty<0 AND posting_date <= '2026-09-25'
        GROUP BY item_code) t
        WHERE t.s BETWEEN -124.1 AND -120.1 ORDER BY ABS(t.s + 122.1) LIMIT 10""", as_dict=True):
        print("  D1|", dict(r))
    for r in frappe.db.sql("""SELECT item_code, posting_date, voucher_no, actual_qty
        FROM `tabStock Ledger Entry` WHERE ABS(actual_qty) BETWEEN 122.05 AND 122.15 LIMIT 10""", as_dict=True):
        print("  D2|", dict(r))
    for r in frappe.db.sql("""SELECT sbe.batch_no, sabb.voucher_no, se.stock_entry_type, se.posting_date,
        ROUND(SUM(sbe.qty),4) q
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        LEFT JOIN `tabStock Entry` se ON se.name=sabb.voucher_no AND sabb.voucher_type='Stock Entry'
        WHERE sbe.item_code='YRD 0048' AND sabb.docstatus=1 AND IFNULL(sabb.is_cancelled,0)=0
          AND IFNULL(sbe.is_cancelled,0)=0
        GROUP BY sbe.batch_no, sabb.voucher_no ORDER BY sbe.batch_no, se.posting_date""", as_dict=True):
        print("  D3|", dict(r))
    tot = frappe.db.sql("""SELECT ROUND(SUM(actual_qty),4) FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0""")[0][0]
    cut = frappe.db.sql("""SELECT ROUND(SUM(actual_qty),4) FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0 AND actual_qty<0 AND posting_date<='2026-09-25'""")[0][0]
    print("  D4| YRD0048 tum_net=", tot, "| <=25.09 tuketim=", cut)
    print("DONE|", frappe.utils.now())