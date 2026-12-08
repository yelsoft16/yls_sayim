import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== BIN DURUMU ==")
    print("BIN26_ALL|", frappe.db.sql(
        "SELECT warehouse, actual_qty, reserved_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'",
        as_dict=True))

    print()
    print("== ESKİ KOD KALINTILARI ==")
    for t, col in [("Item", "name"), ("Bin", "item_code"), ("Stock Ledger Entry", "item_code"),
                   ("Serial and Batch Entry", "item_code"), ("Batch", "name"), ("Batch", "item"),
                   ("BOM Item", "item_code"), ("Stock Entry Detail", "item_code"),
                   ("Stock Reconciliation Item", "item_code")]:
        q = f"SELECT COUNT(*) c FROM `tab{t}` WHERE {col} LIKE 'YRD 0037%%'"
        print(f"  {t}.{col}|", frappe.db.sql(q)[0][0])

    print()
    print("== REPOST KUYRUĞU ==")
    try:
        print("RIV|", frappe.db.sql(
            """SELECT name, docstatus, status, item_code, warehouse FROM `tabRepost Item Valuation`
               WHERE item_code IN ('YRD 0026','YRD 0037') OR item_code IS NULL
               ORDER BY creation DESC LIMIT 10""", as_dict=True))
    except Exception as e:
        print("RIV_HATA|", repr(e)[:100])

    print()
    print("== BIN REPOST (manuel) ==")
    from erpnext.stock.stock_balance import repost_stock
    old = frappe.get_single_value("Stock Settings", "allow_negative_stock")
    frappe.db.set_single_value("Stock Settings", "allow_negative_stock", 1)
    for wh in frappe.get_all("Stock Ledger Entry", "warehouse",
                             filters={"item_code": "YRD 0026"}, pluck="warehouse", distinct=True):
        repost_stock("YRD 0026", wh)
        print("REPOSTED|", wh)
    frappe.db.set_single_value("Stock Settings", "allow_negative_stock", old)
    frappe.db.commit()

    print()
    print("== SON DURUM ==")
    print("BIN26_SON|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("SLE26_SON|", frappe.db.sql(
        "SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026' AND is_cancelled=0")[0][0])