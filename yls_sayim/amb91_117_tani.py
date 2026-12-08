import frappe

KODLAR = ["AMB 0091", "AMB 0117"]


def execute():
    print("NOW|", frappe.utils.now())
    for KOD in KODLAR:
        print("=" * 20, KOD, "=" * 20)
        it = frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "has_batch_no", "has_serial_no", "disabled", "item_group", "is_stock_item"], as_dict=True)
        print("ITEM|", it)
        nm = (it or {}).get("item_name")
        if nm:
            for r in frappe.db.sql("SELECT name, item_name, disabled, has_batch_no FROM `tabItem` WHERE item_name = %s ORDER BY name", nm, as_dict=True):
                print("NAME|", dict(r))
        print("BIN|")
        for r in frappe.db.sql("SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", KOD, as_dict=True):
            print("  ", dict(r))
        print("BATCH|", frappe.db.sql("SELECT name, batch_qty, creation FROM `tabBatch` WHERE item=%s", KOD, as_dict=True))
        print("SBE_N|", frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE item_code=%s", KOD)[0][0])
        print("SLE|", frappe.db.sql("SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0", KOD)[0])
        for r in frappe.db.sql("""SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q, qty_after_transaction qat FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY creation DESC LIMIT 5""", KOD, as_dict=True):
            print("  LAST|", dict(r))
        for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                         ("Purchase Receipt", "tabPurchase Receipt Item"),
                         ("Sales Invoice", "tabSales Invoice Item"),
                         ("Stock Reconciliation", "tabStock Reconciliation Item")):
            rr = frappe.db.sql(f"""SELECT DISTINCT p.name, p.owner FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
                WHERE d.item_code=%s AND p.docstatus=0 LIMIT 5""", KOD, as_dict=True)
            if rr:
                print("DRAFT|", tbl, "|", [dict(x) for x in rr])
        for r in frappe.db.sql("""SELECT po.name, po.status FROM `tabPurchase Order` po
            JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
            WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')""", KOD, as_dict=True):
            print("PO|", dict(r))
        for r in frappe.db.sql("""SELECT name, status FROM `tabRepost Item Valuation`
            WHERE item_code=%s AND status IN ('Queued','In Progress')""", KOD, as_dict=True):
            print("RIV|", dict(r))
        hedef = KOD + "-20260430"
        print("BATCH_HEDEF|", hedef, "| var mi:", bool(frappe.db.exists("Batch", hedef)))
    print()
    print("== BENZER KOD ==")
    for r in frappe.db.sql("""SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
        WHERE name LIKE 'AMB 0091%' OR name LIKE 'AMB 091%' OR name LIKE 'AMB 91%'
           OR name LIKE 'AMB 0117%' OR name LIKE 'AMB 117%'
        ORDER BY name""", as_dict=True):
        print("DEG|", dict(r))
    print("QUEUE_GENEL|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())