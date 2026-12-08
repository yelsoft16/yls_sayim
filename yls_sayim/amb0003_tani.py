import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "AMB 0003"

    print("== 1) KART ==")
    it = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, create_new_batch,
                  batch_number_series, has_serial_no, disabled, is_stock_item, modified, modified_by
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True)
    print("ITEM|", it)
    if not it:
        # benzer kodlara bak
        print("YOK| benzer kodlar:")
        for r in frappe.db.sql(
                """SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
                   WHERE name LIKE 'AMB 0003%%' OR name LIKE 'AMB 003%%' OR name LIKE 'AMB 03%%'
                   ORDER BY name LIMIT 30""", as_dict=True):
            print("   ", r)
        return

    print("== 2) BIN ==")
    for r in frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty, valuation_rate FROM `tabBin`
               WHERE item_code=%s AND (actual_qty != 0 OR reserved_qty != 0)""", kod, as_dict=True):
        print("   ", r)

    print("== 3) SLE ÖZET ==")
    print("   ", frappe.db.sql(
        """SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) net FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0""", kod, as_dict=True)[0])
    print("== 3b) SLE SON 8 ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
               FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
               ORDER BY creation DESC LIMIT 8""", kod, as_dict=True):
        print("   ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|", r["actual_qty"], "->", r["qty_after_transaction"], "|", r["warehouse"][:25])

    print("== 4) PARTİLER ==")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, manufacturing_date, expiry_date, disabled
               FROM `tabBatch` WHERE item=%s ORDER BY creation""", kod, as_dict=True):
        print("   ", r)

    print("== 5) SABB ==")
    print("   cnt:", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE item_code=%s", kod)[0][0])

    print("== 6) BELGELER ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Purchase Invoice", "Purchase Invoice Item"),
                      ("Delivery Note", "Delivery Note Item"),
                      ("Sales Invoice", "Sales Invoice Item"),
                      ("Material Request", "Material Request Item"),
                      ("Purchase Order", "Purchase Order Item")]:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.owner, p.creation FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code=%s ORDER BY p.creation DESC LIMIT 100""", kod, as_dict=True)
            if rows:
                ds = {}
                for r in rows:
                    ds[r["docstatus"]] = ds.get(r["docstatus"], 0) + 1
                print(f"   {dt}| n={len(rows)} | ds: {ds}")
                for r in rows:
                    if r["docstatus"] == 0:
                        print("      DRAFT|", r["name"], "|", r["owner"], "|", str(r["creation"])[:16])
        except Exception as e:
            print(f"   {dt}| ERR", repr(e)[:80])

    print("== 7) RECO SATIRLARI ==")
    for r in frappe.db.sql(
            """SELECT parent, idx, qty, current_qty, batch_no, use_serial_batch_fields, warehouse
               FROM `tabStock Reconciliation Item` WHERE item_code=%s ORDER BY parent""", kod, as_dict=True):
        print("   ", r)

    print("== 8) BOM ==")
    for r in frappe.db.sql(
            "SELECT parent, qty FROM `tabBOM Item` WHERE item_code=%s", kod, as_dict=True):
        print("   ", r)

    print("== 9) BENZER KODLAR (mükerrer kart kontrolü) ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
               WHERE item_name LIKE '%%KARTON%%' AND name LIKE 'AMB%%' AND disabled=0
               ORDER BY name LIMIT 40""", as_dict=True):
        print("   ", r)