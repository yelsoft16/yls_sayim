import frappe


def execute():
    print("NOW|", frappe.utils.now())
    assert frappe.db.exists("Item", "YRD 0037"), "YRD 0037 yok!"
    assert frappe.db.exists("Item", "YRD 0026"), "YRD 0026 yok!"

    f37 = frappe.db.get_value("Item", "YRD 0037",
        ["stock_uom", "is_stock_item", "has_serial_no", "has_batch_no", "has_expiry_date",
         "create_new_batch", "batch_number_series"], as_dict=True)
    f26 = frappe.db.get_value("Item", "YRD 0026",
        ["stock_uom", "is_stock_item", "has_serial_no", "has_batch_no", "has_expiry_date",
         "create_new_batch", "batch_number_series"], as_dict=True)
    print("F37|", f37)
    print("F26|", f26)

    # Merge ön koşulu: stock_uom / is_stock_item / has_serial_no / has_batch_no eşit olmalı
    ok = (f37["stock_uom"] == f26["stock_uom"] and f37["is_stock_item"] == f26["is_stock_item"]
          and f37["has_serial_no"] == f26["has_serial_no"] and f37["has_batch_no"] == f26["has_batch_no"])
    print("PREREQ_OK|", ok)
    if not ok:
        # Hedef kartı (YRD 0026) kaynak (YRD 0037) özelliklerine uydur
        d = frappe.get_doc("Item", "YRD 0026")
        changed = []
        if f37["has_batch_no"] and not d.has_batch_no:
            d.has_batch_no = 1
            changed.append("has_batch_no->1")
        if f37.get("has_expiry_date") and not d.has_expiry_date:
            d.has_expiry_date = 1
            changed.append("has_expiry_date->1")
        if changed:
            d.flags.ignore_permissions = True
            d.save()
            frappe.db.commit()
            print("HEDEF_HAZIR|", changed)
        # tekrar kontrol
        f26b = frappe.db.get_value("Item", "YRD 0026",
            ["stock_uom", "is_stock_item", "has_serial_no", "has_batch_no"], as_dict=True)
        print("PREREQ_AFTER|", f26b)

    # MERGE: YRD 0037 -> YRD 0026 (linkler taşınır, 0037 silinir)
    out = frappe.rename_doc("Item", "YRD 0037", "YRD 0026", merge=True,
                            ignore_permissions=True, show_alert=False)
    frappe.db.commit()
    print("RENAME_OUT|", out)

    # ---- DOĞRULAMA ----
    print("YRD0037_EXISTS|", bool(frappe.db.exists("Item", "YRD 0037")))
    print("YRD0026|", frappe.db.get_value("Item", "YRD 0026",
        ["item_name", "has_batch_no", "has_expiry_date", "disabled"], as_dict=True))
    print("BIN26|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("SLE26|", frappe.db.sql(
        """SELECT posting_date, voucher_no, actual_qty, qty_after_transaction FROM `tabStock Ledger Entry`
           WHERE item_code='YRD 0026' ORDER BY posting_date, creation""", as_dict=True))
    print("BATCH26|", frappe.db.sql(
        "SELECT name, item, batch_qty, expiry_date FROM `tabBatch` WHERE item='YRD 0026'", as_dict=True))
    print("SABB26|", frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name WHERE sbe.item_code='YRD 0026'""",
        as_dict=True))
    print("BOM_ROWS26|", frappe.db.sql(
        "SELECT parent, item_code, qty FROM `tabBOM Item` WHERE item_code='YRD 0026' ORDER BY parent",
        as_dict=True))
    print("BOM_ROWS37_LEFT|", frappe.db.sql(
        "SELECT parent FROM `tabBOM Item` WHERE item_code='YRD 0037'", as_dict=True))
    print("STE26|", frappe.db.sql(
        "SELECT parent, qty FROM `tabStock Entry Detail` WHERE item_code='YRD 0026' ORDER BY parent", as_dict=True))
    print("RECO26|", frappe.db.sql(
        "SELECT parent, qty, batch_no FROM `tabStock Reconciliation Item` WHERE item_code='YRD 0026'",
        as_dict=True))
    print("COMMENT|", frappe.db.sql(
        """SELECT creation, content FROM `tabComment`
           WHERE reference_doctype='Item' AND reference_name='YRD 0026'
             AND content LIKE '%%merged%%' ORDER BY creation DESC LIMIT 3""", as_dict=True))