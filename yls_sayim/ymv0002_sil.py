import frappe

FIS = "MAT-STE-2026-00282"
KOD = "YMV 0002"
DEPO = "Sevkiyat - FURISAN"


def execute():
    print("NOW|", frappe.utils.now())
    d = frappe.get_doc("Stock Entry", FIS)
    print("FIS|", {"name": d.name, "type": d.stock_entry_type, "docstatus": d.docstatus,
                   "posting_date": str(d.posting_date), "creation": str(d.creation), "owner": d.owner,
                   "work_order": d.work_order, "remarks": d.remarks})
    print("SATIR|", [(r.item_code, r.qty, r.s_warehouse, r.t_warehouse) for r in d.items])
    print("GL|", frappe.db.sql("""SELECT account, debit, credit FROM `tabGL Entry`
        WHERE voucher_no=%s AND is_cancelled=0""", FIS, as_dict=True))
    print("BAGLANTI|", frappe.db.sql("""SELECT 'SLE' t, COUNT(*) n FROM `tabStock Ledger Entry`
        WHERE voucher_no=%s AND is_cancelled=0 UNION ALL SELECT 'SABB', COUNT(*) FROM `tabSerial and Batch Bundle`
        WHERE voucher_no=%s""", (FIS, FIS), as_dict=True))
    if d.docstatus != 1:
        print("DURDU| fis onayli degil:", d.docstatus)
        return

    d.flags.ignore_permissions = True
    d.cancel()
    frappe.db.commit()
    print("IPTAL| ds=", d.docstatus)
    print("ARA_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty FROM tabBin
        WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True))

    frappe.delete_doc("Stock Entry", FIS, force=1, ignore_permissions=True)
    frappe.db.commit()
    print("SILINDI|", FIS, "| var mi:", frappe.db.exists("Stock Entry", FIS))

    print("SON_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, stock_value FROM tabBin
        WHERE item_code=%s ORDER BY warehouse""", KOD, as_dict=True))
    print("SON_SLE|", frappe.db.sql("""SELECT posting_date, voucher_no, warehouse, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date DESC, creation DESC LIMIT 5""", KOD, as_dict=True))
    print("GL_KALAN|", frappe.db.sql("""SELECT COUNT(*) FROM `tabGL Entry`
        WHERE voucher_no=%s AND is_cancelled=0""", FIS)[0][0])
    print("BITTI|", frappe.utils.now())