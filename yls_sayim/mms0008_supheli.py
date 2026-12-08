import frappe


def execute():
    kod = "MMŞ 0008"

    print("== A) MAT-DN-2026-00439 ve MAT-STE-2026-00439 ==")
    print("DN439|", frappe.db.sql(
        """SELECT name, docstatus, posting_date, customer_name, is_return FROM `tabDelivery Note`
           WHERE name='MAT-DN-2026-00439'""", as_dict=True))
    print("DN439_ITEMS|", frappe.db.sql(
        """SELECT item_code, qty, batch_no FROM `tabDelivery Note Item` WHERE parent='MAT-DN-2026-00439'""",
        as_dict=True))
    print("STE439|", frappe.db.sql(
        """SELECT name, docstatus, posting_date, stock_entry_type FROM `tabStock Entry`
           WHERE name='MAT-STE-2026-00439'""", as_dict=True))
    print("STE439_ITEMS|", frappe.db.sql(
        """SELECT item_code, qty, s_warehouse, t_warehouse FROM `tabStock Entry Detail`
           WHERE parent='MAT-STE-2026-00439'""", as_dict=True))

    print()
    print("== B) AĞUSTOS-EYLÜL TÜM SLE ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, creation
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0 AND posting_date >= '2026-08-01'
               ORDER BY posting_date, creation""", kod, as_dict=True):
        print("  S|", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|q=", r["actual_qty"], "|sonra=", r["qty_after_transaction"])

    print()
    print("== C) AĞUSTOS-EYLÜL TÜM DN (her statü) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, p.is_return, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.posting_date >= '2026-08-01'
               ORDER BY p.posting_date, p.name""", kod, as_dict=True):
        print("  D|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|ret=", r["is_return"],
              "|", (r["customer_name"] or "")[:38], "|qty=", r["qty"])

    print()
    print("== D) AĞUSTOS-EYLÜL TÜM STE (her statü) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.stock_entry_type, c.qty, c.s_warehouse, c.t_warehouse
               FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.posting_date >= '2026-08-01'
               ORDER BY p.posting_date, p.name""", kod, as_dict=True):
        print("  S|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|", r["stock_entry_type"],
              "|qty=", r["qty"], "|", (r["s_warehouse"] or "-")[:14], "-> ", (r["t_warehouse"] or "-")[:14])

    print()
    print("== E) RECO 00123 (29.09) ==")
    print("RECO|", frappe.db.sql(
        """SELECT p.name, p.docstatus, p.posting_date, c.item_code, c.qty, c.warehouse, c.batch_no
           FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
           WHERE p.name='MAT-RECO-2026-00123'""", as_dict=True))
    print("RECO_SLE|", frappe.db.sql(
        """SELECT posting_date, actual_qty, qty_after_transaction FROM `tabStock Ledger Entry`
           WHERE voucher_no='MAT-RECO-2026-00123' AND item_code=%s""", kod, as_dict=True))

    print()
    print("== F) SABB - MMŞ 0008 (son 20) ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.voucher_no, sabb.voucher_type, sabb.docstatus, sbe.batch_no, sbe.qty, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True):
        print("  B|", r["creation"], "|", r["voucher_no"], "|", r["voucher_type"], "|ds=", r["docstatus"],
              "|", r["batch_no"], "|qty=", r["qty"])