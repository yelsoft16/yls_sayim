import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "AMB 0087"

    print("== 1) KART ==")
    print("ITEM|", frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, create_new_batch,
                  disabled, is_stock_item, allow_negative_stock, valuation_method
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True))

    print("== 2) BIN ==")
    for r in frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s", kod, as_dict=True):
        print("  ", r)

    print("== 3) SLE (aktif) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction,
                      warehouse, is_cancelled
               FROM `tabStock Ledger Entry` WHERE item_code=%s
               ORDER BY posting_date, creation""", kod, as_dict=True):
        print("  ", r)

    print("== 4) SLE (iptal) ==")
    n = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=1", kod)[0][0]
    print("  iptal satir:", n)

    print("== 5) PARTİLER ==")
    for r in frappe.db.sql(
            "SELECT name, batch_qty, expiry_date, manufacturing_date, disabled, creation FROM `tabBatch` WHERE item=%s",
            kod, as_dict=True):
        print("  ", r)

    print("== 6) BELGE KULLANIMLARI ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item"),
                      ("BOM", "BOM Item")]:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.creation FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent WHERE c.item_code=%s
                    ORDER BY p.creation DESC LIMIT 30""", kod, as_dict=True)
            if rows:
                print(f"  {dt}| {len(rows)}")
                for r in rows:
                    print("     ", r["creation"], "|", r["name"], "|ds=", r["docstatus"])
        except Exception as e:
            print(f"  {dt}| ERR", repr(e)[:70])

    print("== 7) SABB ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True):
        print("  ", r)

    print("== 8) TOPLAM ==")
    t = frappe.db.sql(
        """SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) t FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0""", kod, as_dict=True)
    print("  SLE toplam|", t)
    b = frappe.db.sql(
        "SELECT COALESCE(SUM(actual_qty),0) t FROM `tabBin` WHERE item_code=%s", kod, as_dict=True)
    print("  BIN toplam|", b)