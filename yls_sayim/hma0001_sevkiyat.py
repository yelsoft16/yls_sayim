import frappe

KOD = "HMA 0001"
DEPO = "Sevkiyat - FURISAN"


def execute():
    print("NOW|", frappe.utils.now())
    print("== HMA 0001 SEVKIYAT HAREKETLERI (kronolojik) ==")
    rows = frappe.db.sql("""SELECT name, posting_date, posting_time, voucher_type, voucher_no,
        actual_qty, qty_after_transaction, incoming_rate, outgoing_rate, valuation_rate,
        stock_value_difference, owner, creation
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND warehouse=%s AND is_cancelled=0
        ORDER BY posting_date, posting_time, creation""", (KOD, DEPO), as_dict=True)
    tot = 0.0
    for r in rows:
        print("SLE|", dict(r))
    print("SATIR|", len(rows))
    print("TOPLAM_NET|", round(sum(float(r["actual_qty"]) for r in rows), 3))
    print("== FIŞ DETAYLARI ==")
    seen = set()
    for r in rows:
        if r["voucher_no"] in seen:
            continue
        seen.add(r["voucher_no"])
        if r["voucher_type"] == "Stock Entry":
            h = frappe.db.get_value("Stock Entry", r["voucher_no"],
                ["stock_entry_type", "purpose", "work_order", "docstatus", "remarks", "owner"], as_dict=True)
            print("SE|", r["voucher_no"], "|", dict(h) if h else None)
            for d in frappe.db.sql("""SELECT item_code, s_warehouse, t_warehouse, qty
                FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", r["voucher_no"], as_dict=True):
                print("   SATIR|", dict(d))
        else:
            h = frappe.db.get_value(r["voucher_type"], r["voucher_no"], ["docstatus"], as_dict=True)
            print("DIGER|", r["voucher_type"], r["voucher_no"], "|", dict(h) if h else None)
    print("== SABB / PARTI ==")
    for r in frappe.db.sql("""SELECT sabb.voucher_no, sbe.batch_no, sbe.qty, sbe.is_outward
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s AND sabb.voucher_type='Stock Entry'
          AND sabb.voucher_no IN (SELECT voucher_no FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND warehouse=%s AND is_cancelled=0)
        ORDER BY sabb.creation""", (KOD, KOD, DEPO), as_dict=True):
        print("SABB|", dict(r))
    print("DONE|", frappe.utils.now())