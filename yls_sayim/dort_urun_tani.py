import frappe

KODLAR = ["AMB 0104", "AMB 0118", "AMB 0119", "AMB 0093"]


def execute():
    print("NOW|", frappe.utils.now())
    for kod in KODLAR:
        print("=" * 60)
        print("ITEM|", kod)
        it = frappe.db.sql(
            """SELECT name, item_name, item_group, stock_uom, has_batch_no, create_new_batch,
                      disabled, is_stock_item, modified
               FROM `tabItem` WHERE name=%s""", kod, as_dict=True)
        print("  KART|", it)

        print("  BIN|", frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty, valuation_rate FROM `tabBin`
               WHERE item_code=%s AND (actual_qty != 0 OR reserved_qty != 0)""", kod, as_dict=True))

        print("  SLE_ozet|", frappe.db.sql(
            """SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) net FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0""", kod, as_dict=True)[0])
        for r in frappe.db.sql(
                """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
                   FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
                   ORDER BY creation DESC LIMIT 8""", kod, as_dict=True):
            print("  SLE|", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
                  "|", r["actual_qty"], "->", r["qty_after_transaction"], "|", r["warehouse"][:28])

        print("  PARTILER|", frappe.db.sql(
            """SELECT name, batch_qty, manufacturing_date, disabled FROM `tabBatch`
               WHERE item=%s ORDER BY creation""", kod, as_dict=True))

        print("  SABB_cnt|", frappe.db.sql(
            "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE item_code=%s", kod)[0][0])

        for dt, child in [("Stock Entry", "Stock Entry Detail"),
                          ("Stock Reconciliation", "Stock Reconciliation Item"),
                          ("Purchase Receipt", "Purchase Receipt Item"),
                          ("Delivery Note", "Delivery Note Item")]:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.owner, p.creation FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code=%s ORDER BY p.creation DESC LIMIT 60""", kod, as_dict=True)
            if rows:
                ds = {}
                for r in rows:
                    ds[r["docstatus"]] = ds.get(r["docstatus"], 0) + 1
                print(f"  {dt}| n={len(rows)} | ds: {ds}")
                for r in rows:
                    if r["docstatus"] == 0:
                        print("     DRAFT|", r["name"], "|", r["owner"], "|", str(r["creation"])[:16])

        # Rezervasyon (Sales Order) kontrolu
        try:
            rsv = frappe.db.sql(
                """SELECT so.name, so.docstatus, soi.qty, soi.delivered_qty
                   FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
                   WHERE soi.item_code=%s AND so.docstatus=1 AND soi.qty > soi.delivered_qty
                   LIMIT 10""", kod, as_dict=True)
            if rsv:
                print("  ACIK_SIPARIS|", rsv)
        except Exception as e:
            print("  SO_ERR|", repr(e)[:100])

        # BOM'da kullanim
        try:
            bm = frappe.db.sql(
                """SELECT bi.parent, b.item, b.is_default, b.docstatus, bi.qty
                   FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
                   WHERE bi.item_code=%s AND b.docstatus=1 LIMIT 20""", kod, as_dict=True)
            if bm:
                print("  BOM_N|", len(bm), "|", bm[:6])
        except Exception as e:
            print("  BOM_ERR|", repr(e)[:100])
    print("BITTI|", frappe.utils.now())