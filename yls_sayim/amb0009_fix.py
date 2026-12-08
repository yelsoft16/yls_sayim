import frappe

KOD = "AMB 0009"
DEPO = "Yardımcı Malzeme - FURISAN"
SIRKET = "Furisan Gıda Sanayi"
ESKI = "MAT-STE-2026-00896"


def execute():
    print("NOW|", frappe.utils.now())
    b = frappe.db.sql("""SELECT warehouse, actual_qty, stock_value FROM tabBin
        WHERE item_code=%s AND actual_qty != 0""", KOD, as_dict=True)
    print("ONCE_BIN|", b)
    eski = frappe.db.get_value("Stock Entry", ESKI, ["docstatus", "posting_date", "stock_entry_type"], as_dict=True)
    print("ESKI|", eski)
    if not eski:
        print("DURDU| eski fis yok")
        return
    qty = 516.0
    if eski.docstatus == 1:
        d = frappe.get_doc("Stock Entry", ESKI)
        d.flags.ignore_permissions = True
        d.cancel()
        frappe.db.commit()
        print("IPTAL|", ESKI, "| ds=", d.docstatus)
    elif eski.docstatus == 0:
        frappe.delete_doc("Stock Entry", ESKI, force=1, ignore_permissions=True)
        frappe.db.commit()
        print("TASLAK_SILINDI|", ESKI)

    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = "Material Receipt"
    se.purpose = "Material Receipt"
    se.company = SIRKET
    se.set_posting_time = 1
    se.posting_date = frappe.utils.today()
    se.posting_time = frappe.utils.nowtime()[:8]
    r = se.append("items", {})
    r.item_code = KOD
    r.t_warehouse = DEPO
    r.qty = qty
    r.uom = "ADET"
    r.allow_zero_valuation_rate = 1
    se.flags.ignore_permissions = True
    se.insert(ignore_permissions=True)
    se.submit()
    frappe.db.commit()
    print("YENI_RECEIPT|", se.name, "| ds=", se.docstatus, "| tarih:", se.posting_date, "| qty:", qty)

    print("SON_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code=%s""", KOD, as_dict=True))
    print("SON_SLE|", frappe.db.sql("""SELECT posting_date, voucher_no, actual_qty, qty_after_transaction
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date DESC, creation DESC LIMIT 4""", KOD, as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())