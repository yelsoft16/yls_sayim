import frappe

KOD = "AMB 0018"
SIRKET = "Furisan Gıda Sanayi"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", KOD, ["stock_uom", "has_batch_no", "is_stock_item", "disabled"], as_dict=True)
    print("ITEM|", dict(it))
    if not it or not it.is_stock_item:
        print("DURDU| stok kalemi degil")
        return
    if it.has_batch_no:
        print("DURDU| has_batch_no zaten 1")
        return
    uom = it.stock_uom

    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Purchase Invoice", "tabPurchase Invoice Item"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item")):
        rr = frappe.db.sql(f"""SELECT DISTINCT p.name FROM `tab{tbl}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code=%s AND p.docstatus=0 LIMIT 5""", KOD, as_dict=True)
        if rr:
            print("DURDU| taslak var:", tbl, [x.name for x in rr])
            return

    q = frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0]
    print("QUEUE_ONCE|", q)
    if q:
        print("DURDU| repost kuyrugu dolu, once flush")
        return

    binlar = frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True)
    print("ONCE_BIN|", binlar)
    neg = [b for b in binlar if float(b["actual_qty"]) < 0]
    pos = [b for b in binlar if float(b["actual_qty"]) > 0]
    if len(binlar) > 1:
        print("DURDU| birden fazla depoda bakiye var")
        return

    if neg:
        b = neg[0]
        eksik = abs(float(b["actual_qty"]))
        deger_once = float(b["stock_value"] or 0)
        print("NEGATIF|", b["warehouse"], "|", -eksik, "| deger:", deger_once)
        se = frappe.new_doc("Stock Entry")
        se.stock_entry_type = "Material Receipt"
        se.purpose = "Material Receipt"
        se.company = SIRKET
        se.set_posting_time = 1
        se.posting_date = frappe.utils.today()
        se.posting_time = frappe.utils.nowtime()[:8]
        r = se.append("items", {})
        r.item_code = KOD
        r.t_warehouse = b["warehouse"]
        r.qty = eksik
        r.uom = uom
        r.allow_zero_valuation_rate = 1
        se.flags.ignore_permissions = True
        se.insert(ignore_permissions=True)
        se.submit()
        frappe.db.commit()
        print("A_DUZELTME|", se.name, "| ds=", se.docstatus, "| +", eksik)
        print("ARA_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, stock_value FROM tabBin
            WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True))
    elif pos:
        print("DURDU| pozitif stok var, standart issue/receipt dongusu gerekir")
        return

    frappe.db.set_value("Item", KOD, "has_batch_no", 1)
    frappe.db.commit()
    try:
        frappe.clear_document_cache("Item", KOD)
    except Exception:
        frappe.clear_cache(doctype="Item")
    print("B| has_batch_no=1")

    print("SON_HB|", frappe.db.get_value("Item", KOD, "has_batch_no"))
    print("SON_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code=%s""", KOD, as_dict=True))
    print("SON_BATCH|", frappe.db.sql("SELECT name, batch_qty FROM tabBatch WHERE item=%s", KOD, as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())