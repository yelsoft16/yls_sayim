import frappe


def execute():
    print("NOW|", frappe.utils.now())

    for kod in ["YRD 0037", "YRD 0026"]:
        print(f"===== {kod} =====")
        r = frappe.db.sql(
            """SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled,
                      creation, modified, modified_by
               FROM `tabItem` WHERE name=%s""", kod, as_dict=True)
        print("  ITEM|", r)
        b = frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s AND (actual_qty!=0 OR valuation_rate!=0)",
            kod, as_dict=True)
        print("  BIN|", b)
        s = frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction,
                      warehouse, creation
               FROM `tabStock Ledger Entry` WHERE item_code=%s
               ORDER BY posting_date, creation""", kod, as_dict=True)
        print("  SLE|", len(s))
        for x in s:
            print("     ", x["posting_date"], "|", x["voucher_type"][:14], "|", x["voucher_no"],
                  "|q=", x["actual_qty"], "|sonra=", x["qty_after_transaction"], "|", x["warehouse"][:22])
        bt = frappe.db.sql(
            "SELECT name, batch_qty, creation FROM `tabBatch` WHERE item=%s", kod, as_dict=True)
        print("  BATCH|", bt)
        # SABB
        sb = frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True)
        print("  SABB|", len(sb))
        for x in sb:
            print("     ", x["voucher_no"], "|ds=", x["docstatus"], "|", x["batch_no"], "|", x["qty"])
        print()

    print("== DOKÜMAN KULLANIMLARI ==")
    for kod in ["YRD 0037", "YRD 0026"]:
        print(f"-- {kod}")
        docs = []
        for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                          ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
                          ("Sales Invoice", "Sales Invoice Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                          ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item")]:
            rows = frappe.db.sql(
                f"""SELECT p.name, p.docstatus, p.creation, p.owner FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent WHERE c.item_code=%s
                    ORDER BY p.creation DESC LIMIT 20""", kod, as_dict=True)
            for x in rows:
                docs.append((x["creation"], dt, x["name"], x["docstatus"], x["owner"]))
        docs.sort(reverse=True)
        print("   toplam:", len(docs))
        for x in docs[:25]:
            print("    ", x[0], "|", x[1], "|", x[2], "|ds=", x[3], "|", x[4])