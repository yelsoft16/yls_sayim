import frappe


def execute():
    print("NOW|", frappe.utils.now())
    for r in frappe.db.sql("""SELECT pr.name, pr.posting_date, pr.docstatus, pri.qty, pri.warehouse
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code='HMA 0001' AND pr.is_return=1 ORDER BY pr.posting_date""", as_dict=True):
        print("IADE|", dict(r))
    print("SLE|", frappe.db.sql("""SELECT voucher_no, warehouse, actual_qty, is_cancelled, docstatus
        FROM `tabStock Ledger Entry` WHERE item_code='HMA 0001'
        AND voucher_no IN (SELECT name FROM `tabPurchase Receipt` WHERE is_return=1)
        ORDER BY posting_date""", as_dict=True))
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty FROM tabBin
        WHERE item_code='HMA 0001' AND actual_qty != 0""", as_dict=True))