import frappe

ITEM = "AMB 0082"


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) IPTAL SLE SATIRLARI ==")
    for r in frappe.db.sql("""SELECT name, posting_date, voucher_type, voucher_no, actual_qty,
        qty_after_transaction qat FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=1 ORDER BY posting_date""", (ITEM,), as_dict=True):
        print("CAN|", r.name, "|", r.posting_date, "|", r.voucher_type, r.voucher_no,
              "| q=", float(r.actual_qty), "| qat=", float(r.qat))

    print()
    print("== 2) AKTIF ama VOUCHER'I IPTAL/BULUNAMAYAN SATIRLAR ==")
    rows = frappe.db.sql("""SELECT name, posting_date, voucher_type vt, voucher_no vn, actual_qty q
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0""", (ITEM,), as_dict=True)
    for vt in ("Stock Entry", "Purchase Receipt", "Purchase Invoice", "Delivery Note", "Stock Reconciliation"):
        nos = [r.vn for r in rows if r.vt == vt and r.vn]
        if not nos:
            continue
        ds_map = {x.name: x.docstatus for x in frappe.db.sql(
            f"SELECT name, docstatus FROM `tab{vt}` WHERE name IN %(n)s", {"n": nos}, as_dict=True)}
        for r in rows:
            if r.vt != vt or not r.vn:
                continue
            ds = ds_map.get(r.vn)
            if ds is None:
                print("HAYALET|", r.name, "|", vt, r.vn, "| q=", float(r.q), "| doc yok!")
            elif ds == 2:
                print("STALE|", r.name, "|", vt, r.vn, "| q=", float(r.q), "| dokuman iptal!")

    print()
    print("== 3) 105 ARAMA ==")
    for r in frappe.db.sql("""SELECT name, posting_date, voucher_type vt, voucher_no vn, actual_qty q, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND ABS(actual_qty) > 100 AND ABS(actual_qty) < 110
        ORDER BY posting_date""", (ITEM,), as_dict=True):
        print("Q105|", r.name, "|", r.posting_date, "|", r.vt, r.vn, "| q=", float(r.q), "| iptal=", r.is_cancelled)

    print()
    print("== 4) BEKLEYEN BELGELER ==")
    n = 0
    for r in frappe.db.sql("""SELECT po.name, po.status, poi.qty, poi.received_qty, poi.warehouse
        FROM `tabPurchase Order` po JOIN `tabPurchase Order Item` poi ON poi.parent=po.name
        WHERE poi.item_code=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Completed')
        ORDER BY po.name""", (ITEM,), as_dict=True):
        n += 1
        print("OPEN_PO|", r.name, "|", r.status, "| q=", r.qty, "| alinan=", r.received_qty, "|", r.warehouse)
    for r in frappe.db.sql("""SELECT pr.name, pr.status FROM `tabPurchase Receipt` pr
        JOIN `tabPurchase Receipt Item` d ON d.parent=pr.name
        WHERE d.item_code=%s AND pr.docstatus=0""", (ITEM,), as_dict=True):
        n += 1
        print("DRAFT_PR|", r.name, "|", r.status)
    for r in frappe.db.sql("""SELECT pi.name FROM `tabPurchase Invoice` pi
        JOIN `tabPurchase Invoice Item` d ON d.parent=pi.name
        WHERE d.item_code=%s AND pi.docstatus=0""", (ITEM,), as_dict=True):
        n += 1
        print("DRAFT_PI|", r.name)
    for r in frappe.db.sql("""SELECT mr.name, mr.status FROM `tabMaterial Request` mr
        JOIN `tabMaterial Request Item` d ON d.parent=mr.name
        WHERE d.item_code=%s AND mr.docstatus=0""", (ITEM,), as_dict=True):
        n += 1
        print("DRAFT_MR|", r.name, "|", r.status)
    if not n:
        print("(taslak/acik belge yok)")

    print()
    print("== 5) SON QAT & BIN TEKRAR ==")
    last = frappe.db.sql("""SELECT qty_after_transaction FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 ORDER BY posting_date DESC, posting_time DESC, creation DESC, name DESC LIMIT 1""", (ITEM,))[0][0]
    binq = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", (ITEM,))[0][0]
    print("LAST_QAT|", float(last), "| BIN|", float(binq))
    print("DONE|", frappe.utils.now())
