import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 29.09 (DÜN) VE 30.09 (BUGÜN) TÜM MMŞ 0008 HAREKETLERİ ==")
    rows = frappe.db.sql(
        """SELECT posting_date, creation, voucher_type, voucher_no, actual_qty, qty_after_transaction, is_cancelled
           FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0008'
             AND creation >= '2026-09-29 00:00:00'
           ORDER BY creation""", as_dict=True)
    if not rows:
        print("  (yok)")
    for r in rows:
        print("  ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|q=", r["actual_qty"], "|sonra=", r["qty_after_transaction"], "|iptal=", r["is_cancelled"])

    print()
    print("== DÜN BUGÜN DEĞİŞEN/OLUŞAN BELGELER (MMŞ 0008 İÇEREN) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Sales Invoice", "Sales Invoice Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.modified, p.modified_by, c.qty
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='MMŞ 0008' AND p.modified >= '2026-09-29 00:00:00'
                ORDER BY p.modified DESC""", as_dict=True)
        if rows:
            print(f"-- {dt}")
            for r in rows:
                print("   ", r["name"], "|ds=", r["docstatus"], "|", r["modified"], "|", r["modified_by"],
                      "|qty=", r["qty"])

    print()
    print("== BATCH KARTLARI (MMŞ 0008) SON DURUM ==")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation, modified, modified_by
               FROM `tabBatch` WHERE item='MMŞ 0008' ORDER BY creation""", as_dict=True):
        print("  ", r)

    print()
    print("== BATCH 20260430 KULLANIM ÖZETİ ==")
    print("  ", frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.qty, sabb.creation FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-20260430' ORDER BY sabb.creation""", as_dict=True))

    print()
    print("== BATCH DNSP225 KULLANIM ÖZETİ ==")
    print("  ", frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.qty, sabb.docstatus, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-DNSP225' ORDER BY sabb.creation""", as_dict=True))