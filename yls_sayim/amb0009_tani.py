import frappe

KOD = "AMB 0009"


def execute():
    print("NOW|", frappe.utils.now())
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, projected_qty, stock_value
        FROM tabBin WHERE item_code=%s ORDER BY warehouse""", KOD, as_dict=True))
    print("BUGUN_SLE|", frappe.db.sql("""SELECT posting_date, posting_time, voucher_type, voucher_no,
        warehouse, actual_qty, qty_after_transaction, is_cancelled, docstatus, owner
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND posting_date>='2026-10-29'
        ORDER BY creation""", KOD, as_dict=True))
    print("TASLAK_SE|", frappe.db.sql("""SELECT p.name, p.stock_entry_type, p.docstatus, p.owner,
        p.posting_date, d.qty, d.s_warehouse, d.t_warehouse
        FROM `tabStock Entry` p JOIN `tabStock Entry Detail` d ON d.parent=p.name
        WHERE d.item_code=%s ORDER BY p.creation DESC LIMIT 8""", KOD, as_dict=True))
    print("TASLAK_PR|", frappe.db.sql("""SELECT p.name, p.docstatus, p.owner, p.posting_date, d.qty, d.warehouse
        FROM `tabPurchase Receipt` p JOIN `tabPurchase Receipt Item` d ON d.parent=p.name
        WHERE d.item_code=%s ORDER BY p.creation DESC LIMIT 5""", KOD, as_dict=True))
    print("RECO|", frappe.db.sql("""SELECT p.name, p.docstatus, p.owner, p.posting_date, d.qty, d.warehouse
        FROM `tabStock Reconciliation` p JOIN `tabStock Reconciliation Item` d ON d.parent=p.name
        WHERE d.item_code=%s ORDER BY p.creation DESC LIMIT 5""", KOD, as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])