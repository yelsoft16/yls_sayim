import frappe


def execute():
    print("NOW|", frappe.utils.now())
    for kod in ["AMB 0087", "AMB 0088", "AMB 0048"]:
        print()
        print("==========", kod, "==========")
        print("ITEM|", frappe.db.get_value("Item", kod,
            ["item_name", "has_batch_no", "disabled", "stock_uom"], as_dict=True))
        print("BIN|", frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True))
        print("BATCH|", frappe.db.sql(
            "SELECT name, batch_qty, expiry_date, disabled FROM `tabBatch` WHERE item=%s", kod, as_dict=True))
        print("YENI_SLE|", frappe.db.sql(
            """SELECT voucher_no, actual_qty, qty_after_transaction, batch_no
               FROM `tabStock Ledger Entry` WHERE item_code=%s AND creation >= '2026-10-01 09:30:00'
               ORDER BY creation""", kod, as_dict=True))
        print("SABB|", frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s""", kod, as_dict=True))

    print()
    print("== 0087 TASLAK SAYIM HÂLÂ DURUYOR MU ==")
    print("HDR|", frappe.db.sql(
        """SELECT name, docstatus, owner, modified FROM `tabStock Reconciliation`
           WHERE name='MAT-RECO-2026-00128'""", as_dict=True))
    print("SATIR|", frappe.db.sql(
        """SELECT item_code, qty, current_qty, batch_no, use_serial_batch_fields
           FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00128'""", as_dict=True))

    print()
    print("== TÜM YENİ STOCK ENTRY'LER (bugün 09:35) ==")
    for r in frappe.db.sql(
            """SELECT name, stock_entry_type, docstatus, posting_date,
                      TIMESTAMP(creation) k FROM `tabStock Entry`
               WHERE creation >= '2026-10-01 09:30:00' ORDER BY creation""", as_dict=True):
        print("  ", r)

    print()
    print("== HIZLI TUTARLILIK: Batch Qty = Bin ==")
    ok = True
    for kod in ["AMB 0087", "AMB 0088", "AMB 0048"]:
        b = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) t FROM `tabBin` WHERE item_code=%s", kod)[0][0]
        bt = frappe.db.sql("SELECT COALESCE(SUM(batch_qty),0) t FROM `tabBatch` WHERE item=%s", kod)[0][0]
        match = "OK" if abs(b - bt) < 0.001 else "FARK!"
        if match != "OK":
            ok = False
        print(f"   {kod}: Bin={b} | BatchQty={bt} -> {match}")
    print("SONUC|", "TÜMÜ TUTARLI" if ok else "FARK VAR!")