import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) RENAME İZİNLERİ ==")
    for dt in ["Item", "Batch", "Stock Ledger Entry", "Serial and Batch Bundle",
               "Serial and Batch Entry", "Bin", "BOM", "Stock Entry Detail"]:
        try:
            ar = frappe.db.get_value("DocType", dt, "allow_rename")
            print("  ", dt, "|allow_rename=", ar)
        except Exception as e:
            print("  ", dt, "HATA", repr(e)[:70])

    print()
    print("== 2) ALAN TİPLERİ ==")
    for dt, f in [("Serial and Batch Entry", "batch_no"), ("Serial and Batch Entry", "item_code"),
                  ("Serial and Batch Bundle", "item_code"), ("Stock Ledger Entry", "item_code"),
                  ("Stock Ledger Entry", "batch_no"), ("Bin", "item_code"), ("Batch", "item"),
                  ("Stock Entry Detail", "item_code"), ("BOM Item", "item_code")]:
        try:
            fld = frappe.get_meta(dt).get_field(f)
            print("  ", dt, ".", f, "|", fld.fieldtype if fld else "YOK",
                  "|options=", (fld.options if fld else None))
        except Exception as e:
            print("  ", dt, ".", f, "HATA", repr(e)[:60])

    print()
    print("== 3) BIN ÇAKIŞMA KONTROLÜ ==")
    print("  Bin0037|", frappe.db.sql(
        "SELECT name, warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0037'", as_dict=True))
    print("  Bin0026|", frappe.db.sql(
        "SELECT name, warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))

    print()
    print("== 4) YEDEK DURUMU ==")
    import os, glob, datetime
    bk = sorted(glob.glob("/home/frappe/frappe-bench/sites/furisan.local/private/backups/*"),
                key=os.path.getmtime, reverse=True)[:10]
    for f in bk:
        print("  BK|", datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime("%Y-%m-%d %H:%M"),
              "|", os.path.basename(f), "|", round(os.path.getsize(f) / 1e6, 1), "MB")

    print()
    print("== 5) REFERANS SAYILARI (merge öncesi) ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("BOM", "BOM Item")]:
        n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{child}` WHERE item_code='YRD 0037'")[0][0]
        print("  ", child, "=", n)
    print("  SLE|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='YRD 0037'")[0][0])
    print("  SABB_entry|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE item_code='YRD 0037'")[0][0])
    print("  SABB_bundle|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Bundle` WHERE item_code='YRD 0037'")[0][0])
    print("  Batch|", frappe.db.sql("SELECT COUNT(*) c FROM `tabBatch` WHERE item='YRD 0037'")[0][0])

    print()
    print("== 6) DL MAP: Item'a link veren tüm alanlar ==")
    from frappe.model.dynamic_links import get_dynamic_link_map
    frappe.cache.delete_value("dynamic_link_map")
    dl = get_dynamic_link_map().get("Item", {})
    print("  DOCTYPE_SAYI|", len(dl))
    for dt, fields in sorted(dl.items()):
        print("   ", dt, "|", [f if isinstance(f, str) else f for f in fields])
