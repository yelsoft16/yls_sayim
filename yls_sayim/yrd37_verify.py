import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM37_EXISTS|", frappe.db.exists("Item", "YRD 0037"))
    print("ITEM26|", frappe.db.get_value("Item", "YRD 0026",
          ["item_name", "has_batch_no", "disabled", "stock_uom"], as_dict=True))
    print("BIN26|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YRD 0026'""", as_dict=True))
    print("SLE26|", frappe.db.sql(
        """SELECT COUNT(*) c, SUM(actual_qty) t, MIN(posting_date) mn, MAX(posting_date) mx
           FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026' AND is_cancelled=0""", as_dict=True))
    print("SLE37|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='YRD 0037'", as_dict=True))
    print("BATCH|", frappe.db.sql(
        "SELECT name, item, batch_qty FROM `tabBatch` WHERE item='YRD 0026'", as_dict=True))
    print("SBE|", frappe.db.sql(
        "SELECT COUNT(*) c, SUM(qty) t FROM `tabSerial and Batch Entry` WHERE item_code='YRD 0026'",
        as_dict=True))
    print("SABB|", frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabSerial and Batch Bundle`
           WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True))
    print("BOM26|", frappe.db.sql(
        "SELECT parent, qty, uom FROM `tabBOM Item` WHERE item_code='YRD 0026' ORDER BY parent", as_dict=True))

    print("== KALAN YRD 0037 REFERANSLARI ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Delivery Note", "Delivery Note Item"), ("Sales Invoice", "Sales Invoice Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"), ("BOM", "BOM Item"),
                      ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item"),
                      ("Sales Order", "Sales Order Item"), ("Pick List", "Pick List Item")]:
        n1 = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{child}` WHERE item_code='YRD 0037'")[0][0]
        n2 = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{child}` WHERE item_code='YRD 0026'")[0][0]
        if n1 or n2:
            print("CNT|", child, "|37=", n1, "|26=", n2)

    for ct in ["tabItem Tax", "tabItem Default", "tabUOM Conversion Detail", "tabItem Reorder", "tabItem Barcode"]:
        n = frappe.db.sql(f"SELECT COUNT(*) c FROM `{ct}` WHERE parent='YRD 0037'")[0][0]
        n26 = frappe.db.sql(f"SELECT COUNT(*) c FROM `{ct}` WHERE parent='YRD 0026'")[0][0]
        print("CH|", ct, "|37=", n, "|26=", n26)

    print("IP|", frappe.db.sql(
        """SELECT item_code, price_list, price_list_rate FROM `tabItem Price`
           WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True))
    print("CM|", frappe.db.sql(
        """SELECT creation, LEFT(content,120) c FROM `tabComment`
           WHERE reference_doctype='Item' AND reference_name='YRD 0026'
           ORDER BY creation DESC LIMIT 3""", as_dict=True))
    print("VER|", frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabVersion`
           WHERE ref_doctype='Item' AND docname IN ('YRD 0026','YRD 0037')""", as_dict=True))