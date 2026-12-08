import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== SE 00737 güncel ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, amended_from, stock_entry_type, purpose, company,
                      posting_date, posting_time, set_posting_time, from_warehouse, to_warehouse,
                      owner, creation, modified, modified_by, total_incoming_value,
                      work_order, purchase_order
               FROM `tabStock Entry` WHERE name='MAT-STE-2026-00737'""", as_dict=True):
        print(" H|", r)
    print(" SUCCESSOR|", frappe.db.sql(
        "SELECT name, docstatus, creation FROM `tabStock Entry` WHERE amended_from='MAT-STE-2026-00737'",
        as_dict=True))
    print(" ITEMS|")
    for r in frappe.db.sql(
            """SELECT idx, item_code, qty, uom, conversion_factor, stock_uom, transfer_qty,
                      basic_rate, amount, valuation_rate, s_warehouse, t_warehouse, batch_no,
                      use_serial_batch_fields, serial_and_batch_bundle, cost_center, expense_account,
                      allow_zero_valuation_rate, set_basic_rate_manually
               FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00737' ORDER BY idx""",
            as_dict=True):
        print("  IT|", r)
    print(" CM|", frappe.db.sql(
        """SELECT creation, owner, LEFT(content,120) c FROM `tabComment`
           WHERE reference_doctype='Stock Entry' AND reference_name='MAT-STE-2026-00737'
           ORDER BY creation DESC LIMIT 8""", as_dict=True))
    print(" VER|", frappe.db.sql(
        """SELECT creation, owner FROM `tabVersion`
           WHERE ref_doctype='Stock Entry' AND docname='MAT-STE-2026-00737'
           ORDER BY creation DESC LIMIT 8""", as_dict=True))

    print("== YHM 0004 şimdi ==")
    print(" BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YHM 0004'""", as_dict=True))
    print(" BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, allow_negative_stock_for_batch FROM `tabBatch`
           WHERE item='YHM 0004'""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      qty_after_transaction, is_cancelled, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YHM 0004'
               ORDER BY creation DESC LIMIT 7""", as_dict=True):
        print("  SLE|", r)

    print("== Son değişiklikler (bu sabah) ==")
    print(" SON_SE|", frappe.db.sql(
        """SELECT name, docstatus, stock_entry_type, owner, modified FROM `tabStock Entry`
           WHERE modified >= '2026-10-02 11:00:00' ORDER BY modified DESC LIMIT 15""", as_dict=True))
    print(" SON_RECO|", frappe.db.sql(
        """SELECT name, docstatus, owner, modified FROM `tabStock Reconciliation`
           WHERE modified >= '2026-10-02 11:00:00' ORDER BY modified DESC LIMIT 10""", as_dict=True))
    print(" SON_YHM0004|", frappe.db.sql(
        """SELECT DISTINCT p.name, p.docstatus, p.modified FROM `tabStock Entry Detail` c
           JOIN `tabStock Entry` p ON p.name=c.parent
           WHERE c.item_code='YHM 0004' AND p.modified >= '2026-10-02 00:00:00'""", as_dict=True))

    print("== Ayarlar ==")
    try:
        print(" STOCK_SETTINGS|", frappe.db.sql(
            "SELECT `field`, `value` FROM tabSingles WHERE doctype='Stock Settings'", as_dict=True))
    except Exception as e:
        print(" SS_ERR|", repr(e)[:120])
    print(" ITEM_FLAG|", frappe.db.get_value("Item", "YHM 0004",
        ["allow_negative_stock", "last_purchase_rate", "has_batch_no"], as_dict=True))
    print(" RAS_VAR|", bool(frappe.db.exists("DocType", "Repost Accounting Ledger Settings")))
    try:
        print(" RAS_VALS|", frappe.db.sql(
            """SELECT `field`, `value` FROM tabSingles
               WHERE doctype='Repost Accounting Ledger Settings'""", as_dict=True))
    except Exception as e:
        print(" RAS_ERR|", repr(e)[:120])

    print("== RIV kuyruğu ==")
    print(" RIV|", frappe.db.sql(
        """SELECT name, status, item_code, voucher_no, creation FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress') ORDER BY creation DESC LIMIT 10""", as_dict=True))

    print("== BOM hedef listesi ==")
    rows = frappe.db.sql(
        """SELECT bi.parent, b.item AS fg, b.is_default, bi.qty, bi.rate, bi.amount
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1 AND b.is_active=1
           ORDER BY bi.parent""", as_dict=True)
    tot = 0.0
    for r in rows:
        print("  B|", r)
        if (r["rate"] or 0) > 100:
            tot += (29.0 - (r["rate"] or 0)) * (r["qty"] or 0)
    print(" HEDEF_SAYI|", len(rows), "| TAHMINI_TOPLAM_FARK|", round(tot, 2))
    print(" DISTINCT_RATE|", frappe.db.sql(
        """SELECT DISTINCT bi.rate FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code='YHM 0004' AND b.docstatus=1""", pluck=True))
    print("DONE|", frappe.utils.now())