import frappe
import os
import inspect
import datetime


def execute():
    print("NOW|", frappe.utils.now())
    print("VER|", frappe.__version__)

    # 0) Yedekler
    bdir = frappe.get_site_path("private", "backups")
    try:
        fs = []
        for f in os.listdir(bdir):
            p = os.path.join(bdir, f)
            fs.append((os.path.getmtime(p), f, os.path.getsize(p)))
        fs.sort(reverse=True)
        print("BACKUP_DIR|", bdir)
        for mt, f, sz in fs[:8]:
            print("BK|", datetime.datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M"), "|", f, "|", sz)
    except Exception as e:
        print("BK_ERR|", repr(e)[:200])

    # 1) Kart son durumları
    print("== ITEM STATES ==")
    for k in ["YRD 0037", "YRD 0026"]:
        print(" ", k, "|", frappe.db.get_value("Item", k, ["item_name", "stock_uom", "is_stock_item",
              "has_serial_no", "has_batch_no", "disabled"], as_dict=True))

    # 2) Stock Reconciliation duplicate precheck (merge validasyonu bunu kontrol eder)
    print("RECO_DUP|", frappe.db.sql(
        """SELECT parent, warehouse, COUNT(*) c FROM `tabStock Reconciliation Item`
           WHERE item_code IN ('YRD 0037','YRD 0026') GROUP BY parent, warehouse HAVING c>1""", as_dict=True))

    # 3) Referans taraması
    print("== REF SWEEP ==")
    pairs = [("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
             ("Purchase Invoice", "Purchase Invoice Item"), ("Delivery Note", "Delivery Note Item"),
             ("Sales Invoice", "Sales Invoice Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
             ("Material Request", "Material Request Item"), ("Purchase Order", "Purchase Order Item"),
             ("Sales Order", "Sales Order Item"), ("Pick List", "Pick List Item"), ("BOM", "BOM Item")]
    for dt, child in pairs:
        try:
            rows = frappe.db.sql(
                f"""SELECT c.item_code, COUNT(*) c2,
                           SUM(CASE WHEN p.docstatus=0 THEN 1 ELSE 0 END) drafts
                    FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.item_code IN ('YRD 0037','YRD 0026') GROUP BY c.item_code""", as_dict=True)
            print("REF|", dt, "|", rows)
        except Exception as e:
            print("REF_ERR|", dt, repr(e)[:80])

    print("IP|", frappe.db.sql(
        """SELECT item_code, price_list, price_list_rate FROM `tabItem Price`
           WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True))
    print("BC|", frappe.db.sql(
        "SELECT parent, barcode FROM `tabItem Barcode` WHERE parent IN ('YRD 0037','YRD 0026')", as_dict=True))
    try:
        print("SRE|", frappe.db.sql(
            "SELECT COUNT(*) c FROM `tabStock Reservation Entry` WHERE item_code='YRD 0037'", as_dict=True))
    except Exception as e:
        print("SRE_ERR|", repr(e)[:80])
    print("BATCH|", frappe.db.sql(
        "SELECT name, item, batch_qty, expiry_date FROM `tabBatch` WHERE item IN ('YRD 0037','YRD 0026')",
        as_dict=True))
    print("BIN|", frappe.db.sql(
        """SELECT item_code, warehouse, actual_qty, valuation_rate FROM `tabBin`
           WHERE item_code IN ('YRD 0037','YRD 0026')""", as_dict=True))
    print("SABB|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Bundle` WHERE item_code IN ('YRD 0037','YRD 0026')",
        as_dict=True))

    # 4) recalculate_bin_qty kaynağı (merge sonrası Bin davranışı)
    from erpnext.stock.doctype.item.item import Item
    try:
        print("RECALC_SRC|", inspect.getsource(Item.recalculate_bin_qty)[:700].replace("\n", " | "))
    except Exception as e:
        print("RECALC_ERR|", repr(e)[:120])

    # 5) Önceki snapshot
    print("SNAP|", os.path.exists("/home/frappe/yrd37_before.json"))