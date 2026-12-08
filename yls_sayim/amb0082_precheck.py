import frappe

ITEM = "AMB 0082"


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) ACIK REPOST KAYITLARI (tum sistem) ==")
    q = frappe.db.sql("""
        SELECT name, item_code, voucher_type, voucher_no, status, docstatus, creation
        FROM `tabRepost Item Valuation`
        WHERE status NOT IN ('Completed', 'Skipped', 'Failed') OR docstatus = 0
        ORDER BY creation DESC LIMIT 30""", as_dict=True)
    print("REPOST_OPEN_N|", len(q))
    for r in q:
        print("  RP|", r.name, "|", r.item_code, "|", r.voucher_type, r.voucher_no,
              "| status=", r.status, "| ds=", r.docstatus, "|", r.creation)

    print()
    print("== B) AMB 0082 repost gecmisi (son 10) ==")
    for r in frappe.db.sql("""
        SELECT name, status, docstatus, voucher_no, creation FROM `tabRepost Item Valuation`
        WHERE item_code=%s ORDER BY creation DESC LIMIT 10""", (ITEM,), as_dict=True):
        print("  RPI|", r)

    print()
    print("== C) SLE zincir kontrolu (aktif satirlar) ==")
    rows = frappe.db.sql("""
        SELECT name, posting_date, posting_time, creation, voucher_type, voucher_no,
               actual_qty, qty_after_transaction, is_cancelled, warehouse
        FROM `tabStock Ledger Entry` WHERE item_code=%s
        ORDER BY posting_date, posting_time, creation, name""", (ITEM,), as_dict=True)
    active = [r for r in rows if not r.is_cancelled]
    canc = [r for r in rows if r.is_cancelled]
    print("SLE_TUM_N|", len(rows), "| aktif=", len(active), "| iptal=", len(canc))
    print("IPTAL_TOPLAM|", round(sum(float(r.actual_qty) for r in canc), 4))
    run = 0.0
    devs = []
    for r in active:
        run += float(r.actual_qty)
        diff = float(r.qty_after_transaction) - run
        if abs(diff) > 0.001:
            devs.append((r, run, diff))
    print("ZINCIR_SAPMA_N|", len(devs))
    for r, run_, diff in devs[:15]:
        print("  DEV|", r.name, "|", r.posting_date, "|", r.voucher_type, r.voucher_no,
              "| q=", float(r.actual_qty), "| qat=", float(r.qty_after_transaction),
              "| kumulatif=", round(run_, 4), "| fark=", round(diff, 4))
    if active:
        last = active[-1]
        print("SON_QAT|", float(last.qty_after_transaction), "| SON_TARIH|", last.posting_date)
    s_act = round(sum(float(r.actual_qty) for r in active), 4)
    print("AKTIF_SUM|", s_act)
    binq = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", (ITEM,))[0][0]
    print("BIN_SUM|", float(binq), "| FARK|", round(float(binq) - s_act, 4))

    print()
    print("== D) GUNCEL DURUM (fix oncesi) ==")
    print("HB|", frappe.db.get_value("Item", ITEM, "has_batch_no"))
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND actual_qty != 0""", (ITEM,), as_dict=True):
        print("BIN|", r.warehouse, "| qty=", float(r.actual_qty), "| rez=", float(r.reserved_qty or 0),
              "| rate=", float(r.valuation_rate or 0), "| deger=", float(r.stock_value or 0))
    dr = frappe.db.sql("""SELECT DISTINCT se.name, se.stock_entry_type, se.posting_date
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE d.item_code=%s AND se.docstatus=0""", (ITEM,), as_dict=True)
    print("TASLAK_N|", len(dr))
    for r in dr:
        print("  DR|", r.name, "|", r.stock_entry_type, "|", r.posting_date)
    print("BATCH|", frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", (ITEM,), as_dict=True))
    print("SABB_N|", frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s""", (ITEM,))[0][0])
    print("DONE|", frappe.utils.now())
