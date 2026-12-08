import frappe

KOD = "HMA 0001"


def execute():
    print("NOW|", frappe.utils.now())
    print("== PURCHASE RECEIPT SATIRLARI (tum) ==")
    for r in frappe.db.sql("""SELECT pr.name, pr.posting_date, pr.docstatus, pr.is_return, pr.supplier,
        pri.qty, pri.warehouse, pri.batch_no
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code=%s ORDER BY pr.posting_date, pr.name""", KOD, as_dict=True):
        print("PR|", dict(r))
    print("== PURCHASE INVOICE SATIRLARI ==")
    for r in frappe.db.sql("""SELECT pi.name, pi.posting_date, pi.docstatus, pi.is_return, pi.update_stock,
        pii.qty, pii.warehouse, pii.batch_no
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code=%s ORDER BY pi.posting_date, pi.name""", KOD, as_dict=True):
        print("PI|", dict(r))
    print("== SLE: ALIS/ALIS IADESI KAYNAKLI HAREKETLER ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty,
        qty_after_transaction, incoming_rate, valuation_rate, is_cancelled, docstatus
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND voucher_type IN ('Purchase Receipt','Purchase Invoice')
        ORDER BY posting_date, creation""", KOD, as_dict=True):
        print("SLE|", dict(r))
    print("== STOCK ENTRY IADE/TRANSFER SATIRLARI (Hammadde'ye giris) ==")
    for r in frappe.db.sql("""SELECT se.name, se.posting_date, se.stock_entry_type, se.docstatus,
        d.s_warehouse, d.t_warehouse, d.qty
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code=%s AND d.t_warehouse IS NOT NULL ORDER BY se.posting_date""", KOD, as_dict=True):
        print("STE|", dict(r))
    print("== TESLIM/IADE BENZERI DIGER EVRAKLAR ==")
    for dt in ("Delivery Note", "Sales Invoice", "Stock Reconciliation"):
        det = {"Delivery Note": "tabDelivery Note Item", "Sales Invoice": "tabSales Invoice Item",
               "Stock Reconciliation": "tabStock Reconciliation Item"}[dt]
        rows = frappe.db.sql(f"""SELECT p.name, p.docstatus, d.qty FROM `tab{dt}` p JOIN `{det}` d ON d.parent=p.name
            WHERE d.item_code=%s""", KOD, as_dict=True)
        print("DIGER|", dt, "|", [dict(x) for x in rows] or "yok")
    print("SON_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, stock_value FROM tabBin
        WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True))
    print("DONE|", frappe.utils.now())