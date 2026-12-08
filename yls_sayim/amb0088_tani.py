import frappe


def execute():
    print("NOW|", frappe.utils.now())

    # ================= AMB 0087 REFRESH =================
    print()
    print("========== AMB 0087 REFRESH ==========")
    print("ITEM|", frappe.db.sql(
        "SELECT name, item_name, has_batch_no, disabled FROM `tabItem` WHERE name='AMB 0087'", as_dict=True))
    print("BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, reserved_qty, valuation_rate
           FROM `tabBin` WHERE item_code='AMB 0087'""", as_dict=True))
    print("SLE_TODAY|", frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty FROM `tabStock Ledger Entry`
           WHERE item_code='AMB 0087' AND creation >= '2026-10-01 08:00:00'
           ORDER BY creation""", as_dict=True))
    print("DRAFT128|", frappe.db.sql(
        """SELECT name, docstatus, owner, modified, modified_by FROM `tabStock Reconciliation`
           WHERE name='MAT-RECO-2026-00128'""", as_dict=True))
    print("DRAFT128_ITEM|", frappe.db.sql(
        """SELECT idx, item_code, qty, current_qty, batch_no, use_serial_batch_fields
           FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00128'""", as_dict=True))
    print("SEARCH87|", frappe.db.sql(
        """SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
           WHERE INSTR(name, '0087') > 0 ORDER BY name""", as_dict=True))

    # ================= AMB 0088 =================
    kod = "AMB 0088"
    print()
    print("========== AMB 0088 ==========")
    print("SEARCH88|", frappe.db.sql(
        """SELECT name, item_name, disabled, has_batch_no, item_group, stock_uom FROM `tabItem`
           WHERE INSTR(name, '0088') > 0 ORDER BY name""", as_dict=True))
    print("ITEM|", frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, create_new_batch,
                  disabled, is_stock_item, valuation_method, allow_negative_stock
           FROM `tabItem` WHERE name=%s""", kod, as_dict=True))
    print("BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, reserved_qty, valuation_rate
           FROM `tabBin` WHERE item_code=%s""", kod, as_dict=True))
    print("SLE|", frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
           FROM `tabStock Ledger Entry` WHERE item_code=%s
           ORDER BY posting_date, creation LIMIT 60""", kod, as_dict=True))
    print("SLE_CANC|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=1", kod)[0][0])
    print("BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, manufacturing_date, expiry_date, disabled, creation
           FROM `tabBatch` WHERE item=%s ORDER BY creation""", kod, as_dict=True))
    print("SABB|", frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True))
    print("BOM|", frappe.db.sql(
        """SELECT bi.parent, bi.qty, b.docstatus, b.is_active, b.item AS mamul
           FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
           WHERE bi.item_code=%s""", kod, as_dict=True))

    print("DOCS|")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item"),
                      ("Sales Order", "Sales Order Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.creation FROM `{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s ORDER BY p.creation DESC LIMIT 20""", kod, as_dict=True)
        if rows:
            print("   ", dt, "|", [(r["name"], r["docstatus"], str(r["creation"])[:16]) for r in rows])

    print("DRAFTS|")
    found = False
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Delivery Note", "Delivery Note Item"), ("Purchase Receipt", "Purchase Receipt Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.owner, p.creation FROM `{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND p.docstatus=0""", kod, as_dict=True)
        for r in rows:
            found = True
            print("   ", dt, "|", r["name"], "|", r["owner"], "|", r["creation"])
    if not found:
        print("    (taslak yok)")

    print("RECO_LINES|", frappe.db.sql(
        """SELECT parent, qty, current_qty, warehouse, batch_no, use_serial_batch_fields
           FROM `tabStock Reconciliation Item` WHERE item_code=%s ORDER BY parent""", kod, as_dict=True))
    print("CM|", frappe.db.sql(
        """SELECT creation, owner, LEFT(content,140) c FROM `tabComment`
           WHERE reference_doctype='Item' AND reference_name=%s ORDER BY creation DESC LIMIT 8""", kod, as_dict=True))
    print("VER|", frappe.db.sql(
        """SELECT creation, owner FROM `tabVersion` WHERE ref_doctype='Item' AND docname=%s
           ORDER BY creation DESC LIMIT 6""", kod, as_dict=True))