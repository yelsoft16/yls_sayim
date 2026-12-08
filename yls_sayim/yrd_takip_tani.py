import frappe

ITEMS = ["YRD 0055", "YRD 0032", "YRD 0056"]
AMB_ITEMS = ["AMB 0087", "AMB 0088", "AMB 0048", "AMB 0003", "AMB 0002", "AMB 0005",
             "AMB 0089", "AMB 0104", "AMB 0118", "AMB 0119", "AMB 0093", "AMB 0012", "AMB 0074"]
VOUCHERS = ["MAT-STE-2026-00682", "MAT-STE-2026-00683",
            "MAT-STE-2026-00716", "MAT-STE-2026-00717",
            "MAT-STE-2026-00741", "MAT-STE-2026-00742",
            "MAT-STE-2026-00745", "MAT-STE-2026-00746"]


def execute():
    print("NOW|", frappe.utils.now())
    print()
    for kod in ITEMS:
        print("=" * 55)
        it = frappe.db.get_value("Item", kod,
            ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled", "item_group"],
            as_dict=True)
        print("ITEM|", kod, "|", dict(it) if it else "YOK!")
        if not it:
            continue
        rows = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
            FROM `tabBin` WHERE item_code=%s ORDER BY warehouse""", kod, as_dict=True)
        for r in rows:
            print("BIN|", r.warehouse, "| qty=", r.actual_qty, "| rez=", r.reserved_qty,
                  "| rate=", r.valuation_rate, "| deger=", r.stock_value)
        if not rows:
            print("BIN| (kayit yok)")
        for r in frappe.db.sql("""SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name""", kod, as_dict=True):
            print("BATCH|", r.name, "| qty=", r.batch_qty)
        n_sb = frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe
            JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
            WHERE sbe.item_code=%s""", kod)[0][0]
        partili = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND IFNULL(batch_no,'')!=''""", kod)[0][0]
        print("SABB_N|", n_sb, "| PARTILI_SLE_N|", partili)
        a = frappe.db.sql("""SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0""", kod)[0]
        c = frappe.db.sql("""SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=1""", kod)[0]
        print("SLE| aktif n/q=", a, "| iptal n/q=", c)
        for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q,
            qty_after_transaction qat, warehouse w, batch_no FROM `tabStock Ledger Entry`
            WHERE item_code=%s ORDER BY posting_date DESC, creation DESC LIMIT 6""", kod, as_dict=True):
            print("  SON|", r.posting_date, "|", r.vt, r.vn, "| q=", r.q, "| qat=", r.qat,
                  "|", r.w, "| parti=", r.batch_no or "-")
        f = frappe.db.sql("SELECT MIN(posting_date) FROM `tabStock Ledger Entry` WHERE item_code=%s", kod)[0][0]
        print("ILK_SLE|", f)
        for tbl, det, col in (("Stock Entry", "tabStock Entry Detail", "stock_entry_type"),
                              ("Purchase Receipt", "tabPurchase Receipt Item", "status"),
                              ("Purchase Invoice", "tabPurchase Invoice Item", "status"),
                              ("Material Request", "tabMaterial Request Item", "status")):
            for r in frappe.db.sql(f"""SELECT DISTINCT p.name, p.{col} c FROM `tab{tbl}` p
                JOIN `{det}` d ON d.parent=p.name WHERE d.item_code=%s AND p.docstatus=0 LIMIT 5""",
                kod, as_dict=True):
                print("TASLAK|", tbl, "|", r.name, "|", r.c)
        for r in frappe.db.sql("""SELECT po.name, po.status, poi.qty FROM `tabPurchase Order` po
            JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
            WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')""",
            kod, as_dict=True):
            print("ACIK_PO|", r.name, "|", r.status, "| q=", r.qty)
    print()
    print("== SON YRD PARTI ADLARI ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, manufacturing_date, creation
        FROM `tabBatch` WHERE item LIKE 'YRD%' ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("YB|", r.name, "|", r.item, "| qty=", r.batch_qty, "| imal=", r.manufacturing_date,
              "|", r.creation)
    print()
    print("== AMB DONUSUM DEGER KONTROLU (Bin) ==")
    for kod in AMB_ITEMS:
        rows = frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
            WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True)
        if rows:
            for r in rows:
                print("BV|", kod, "|", r.warehouse, "| qty=", r.actual_qty,
                      "| rate=", r.valuation_rate, "| deger=", r.stock_value)
        else:
            print("BV|", kod, "| (stok 0)")
    print()
    print("== ORNEK DONUSUM SLE RATE'LERI ==")
    for r in frappe.db.sql("""SELECT voucher_no, item_code, actual_qty, valuation_rate, batch_no, is_cancelled
        FROM `tabStock Ledger Entry` WHERE voucher_no IN %(v)s ORDER BY voucher_no, creation""",
        {"v": VOUCHERS}, as_dict=True):
        print("SLE|", r.voucher_no, "|", r.item_code, "| q=", r.actual_qty,
              "| rate=", r.valuation_rate, "| parti=", r.batch_no or "-", "| iptal=", r.is_cancelled)
    print()
    print("== ORNEK DONUSUM GL ==")
    for r in frappe.db.sql("""SELECT voucher_no, account, debit, credit FROM `tabGL Entry`
        WHERE voucher_no IN %(v)s ORDER BY voucher_no, name""", {"v": VOUCHERS}, as_dict=True):
        print("GL|", r.voucher_no, "|", r.account, "| borc=", r.debit, "| alacak=", r.credit)
    print()
    print("== AMB 0082 GUNCEL ==")
    for r in frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
        WHERE item_code='AMB 0082' AND actual_qty != 0""", as_dict=True):
        print("82BIN|", r.warehouse, "| qty=", r.actual_qty, "| rate=", r.valuation_rate, "| deger=", r.stock_value)
    print("82BATCH|", [dict(x) for x in frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0082'", as_dict=True)])
    print("82SE|", [dict(x) for x in frappe.db.sql(
        """SELECT name, docstatus, stock_entry_type FROM `tabStock Entry`
           WHERE name IN ('MAT-STE-2026-00787','MAT-STE-2026-00788')""", as_dict=True)])
    print("82REPOST|", [dict(x) for x in frappe.db.sql(
        """SELECT name, status FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress')""", as_dict=True)])
    print("DONE|", frappe.utils.now())