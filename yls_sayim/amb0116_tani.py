import frappe

KOD = "AMB 0116"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled", "item_group", "is_stock_item"], as_dict=True)
    print("ITEM|", it)
    print("== BENZER KOD TARAMA ==")
    for r in frappe.db.sql("""SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
        WHERE name LIKE 'AMB 0116%' OR name LIKE 'AMB 00116%' OR name LIKE 'AMB 00016%'
           OR name LIKE 'AMB 0016%' OR name LIKE 'AMB 116%'
        ORDER BY name""", as_dict=True):
        print("DEG|", dict(r))
    print("== ITEM_NAME ESLESME ==")
    if it and it.get("item_name"):
        for r in frappe.db.sql("""SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
            WHERE item_name = %s ORDER BY name""", it.item_name, as_dict=True):
            print("NAME|", dict(r))
    print("== BIN ==")
    for r in frappe.db.sql("SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s", KOD, as_dict=True):
        print("BIN|", dict(r))
    print("== BATCH/SBE/SLE ==")
    for r in frappe.db.sql("SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item=%s", KOD, as_dict=True):
        print("BATCH|", dict(r))
    n = frappe.db.sql("""SELECT COUNT(*) FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent WHERE sbe.item_code=%s""", KOD)[0][0]
    print("SBE_N|", n)
    a = frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0", KOD)[0]
    c = frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=1", KOD)[0]
    print("SLE| aktif:", a, "| iptal:", c)
    for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q, qty_after_transaction qat, warehouse w FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY posting_date DESC, creation DESC LIMIT 8""", KOD, as_dict=True):
        print("LAST|", dict(r))
    print("== TASLAKLAR ==")
    for tbl, det, col in (("Stock Entry", "tabStock Entry Detail", "stock_entry_type"),
                          ("Purchase Receipt", "tabPurchase Receipt Item", "status"),
                          ("Purchase Invoice", "tabPurchase Invoice Item", "status"),
                          ("Sales Invoice", "tabSales Invoice Item", "status"),
                          ("Stock Reconciliation", "tabStock Reconciliation Item", "status")):
        rr = frappe.db.sql(f"SELECT DISTINCT p.name FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name WHERE d.item_code=%s AND p.docstatus=0 LIMIT 10", KOD, as_dict=True)
        if rr:
            print("DRAFT|", tbl, "|", [x.name for x in rr])
    print("== ACIK PO ==")
    for r in frappe.db.sql("""SELECT po.name, po.status, poi.qty, poi.received_qty, poi.warehouse FROM `tabPurchase Order` po JOIN `tabPurchase Order Item` poi ON poi.parent=po.name WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')""", KOD, as_dict=True):
        print("PO|", dict(r))
    print("== SON AMB PARTILERI (konvansiyon) ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation FROM `tabBatch` WHERE item LIKE 'AMB%' ORDER BY creation DESC LIMIT 6""", as_dict=True):
        print("XB|", dict(r))
    print("DONE|", frappe.utils.now())