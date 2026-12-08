import frappe

KOD = "HMA 0001"


def execute():
    print("NOW|", frappe.utils.now())
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code=%s ORDER BY warehouse""", KOD, as_dict=True))
    print("BUGUN_SLE|", frappe.db.sql("""SELECT posting_time, voucher_type, voucher_no, warehouse,
        actual_qty, qty_after_transaction FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND posting_date='2026-10-29' AND is_cancelled=0 ORDER BY creation""", KOD, as_dict=True))
    print("SEVKIYAT_ESKI_SLE|", frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, actual_qty,
        qty_after_transaction, owner, creation FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND warehouse='Sevkiyat - FURISAN' AND is_cancelled=0
        ORDER BY creation DESC LIMIT 6""", KOD, as_dict=True))
    print("TASLAK|", frappe.db.sql("""SELECT DISTINCT p.name, p.stock_entry_type, p.owner FROM `tabStock Entry` p
        JOIN `tabStock Entry Detail` d ON d.parent=p.name WHERE d.item_code=%s AND p.docstatus=0""", KOD, as_dict=True))
    print("TASLAK_PR|", frappe.db.sql("""SELECT DISTINCT p.name, p.is_return, p.owner FROM `tabPurchase Receipt` p
        JOIN `tabPurchase Receipt Item` d ON d.parent=p.name WHERE d.item_code=%s AND p.docstatus=0""", KOD, as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("IADE_TOPLAM|", frappe.db.sql("""SELECT COUNT(*) n, SUM(pri.qty) FROM `tabPurchase Receipt Item` pri
        JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code=%s AND pr.is_return=1 AND pr.docstatus=1""", KOD, as_dict=True))