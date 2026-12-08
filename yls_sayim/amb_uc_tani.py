import frappe

ITEMLER = ["AMB 0087", "AMB 0088", "AMB 0048"]


def tani(kod):
    print()
    print("==========", kod, "==========")
    it = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, create_new_batch,
                  batch_number_series, has_serial_no, disabled, is_stock_item, modified, modified_by
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True)
    print("ITEM|", it)
    if not it:
        print("SKIP| kart yok")
        return
    print("BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, reserved_qty, valuation_rate FROM `tabBin`
           WHERE item_code=%s AND (actual_qty != 0 OR reserved_qty != 0)""", kod, as_dict=True))
    print("SLE|", frappe.db.sql(
        """SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) net FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0""", kod, as_dict=True)[0])
    print("SLE_SON5|")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction
               FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
               ORDER BY creation DESC LIMIT 5""", kod, as_dict=True):
        print("   ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|", r["actual_qty"], "->", r["qty_after_transaction"])
    print("BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, manufacturing_date, expiry_date, disabled
           FROM `tabBatch` WHERE item=%s ORDER BY creation""", kod, as_dict=True))
    print("SABB_CNT|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE item_code=%s", kod)[0][0])

    for dt, child in [("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Purchase Invoice", "Purchase Invoice Item"),
                      ("Delivery Note", "Delivery Note Item"),
                      ("Sales Invoice", "Sales Invoice Item"),
                      ("Material Request", "Material Request Item"),
                      ("Purchase Order", "Purchase Order Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.owner, p.creation FROM `tab{child}` c
                JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s ORDER BY p.creation DESC LIMIT 100""", kod, as_dict=True)
        if rows:
            ds = {}
            for r in rows:
                ds[r["docstatus"]] = ds.get(r["docstatus"], 0) + 1
            print("DOC|", dt, "| n=", len(rows), "| ds:", ds)
            for r in rows:
                if r["docstatus"] == 0:
                    print("     DRAFT|", r["name"], "|", r["owner"], "|", str(r["creation"])[:16])

    print("RECO_SATIR|", frappe.db.sql(
        """SELECT parent, idx, qty, current_qty, batch_no, use_serial_batch_fields, warehouse
           FROM `tabStock Reconciliation Item` WHERE item_code=%s ORDER BY parent""", kod, as_dict=True))
    print("BOM|", frappe.db.sql(
        "SELECT parent, qty FROM `tabBOM Item` WHERE item_code=%s", kod, as_dict=True))


def execute():
    print("NOW|", frappe.utils.now())
    for kod in ITEMLER:
        try:
            tani(kod)
        except Exception as e:
            print("HATA|", kod, "|", repr(e)[:300])
    print()
    print("BITTI|", frappe.utils.now())