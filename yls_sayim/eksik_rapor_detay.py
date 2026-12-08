import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("HM_SU_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, projected_qty
        FROM tabBin WHERE item_code='HM SU'""", as_dict=True))
    print("HM_SU_YARDIMCI_SLE|", frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no,
        actual_qty, qty_after_transaction FROM `tabStock Ledger Entry`
        WHERE item_code='HM SU' AND warehouse='Yardımcı Malzeme - FURISAN' AND is_cancelled=0
        ORDER BY posting_date DESC LIMIT 10""", as_dict=True))
    print("HM_SU_SON_RECO|", frappe.db.sql("""SELECT voucher_no, posting_date, creation FROM `tabStock Ledger Entry`
        WHERE item_code='HM SU' AND voucher_type='Stock Reconciliation' AND is_cancelled=0
        ORDER BY creation DESC LIMIT 5""", as_dict=True))
    print("== RAPORDAKI 10 KALEM: GUNCEL PROJEKSIYON ==")
    for kod in ["MMA 0001-1", "MMA 0001", "MMT 0001", "AMB 0009", "MMP 0002",
                "MME 0001", "MML 0006", "AMB 0114", "AMB 0018"]:
        b = frappe.db.sql("SELECT warehouse, actual_qty, reserved_qty, projected_qty FROM tabBin WHERE item_code=%s AND projected_qty<0", kod, as_dict=True)
        print("KALEM|", kod, "|", [dict(x) for x in b] or "artik ekside degil")
    print("== REZERV KAYNAGI: acik satis emirleri ==")
    for r in frappe.db.sql("""SELECT so.name, so.customer, soi.item_code, soi.qty, soi.delivered_qty,
        (soi.qty - soi.delivered_qty) kalan, so.status
        FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.item_code IN ('MMA 0001-1','MMT 0001','MMP 0002','MME 0001','MML 0006')
        AND so.docstatus=1 AND so.status NOT IN ('Closed','Completed','Cancelled')
        AND (soi.qty - soi.delivered_qty) > 0 ORDER BY soi.item_code""", as_dict=True):
        print("SO|", dict(r))