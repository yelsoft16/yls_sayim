import frappe


def execute():
    print("NOW|", frappe.utils.now())
    for vn in ("MAT-STE-2026-00791", "MAT-STE-2026-00792"):
        rows = frappe.db.sql("""SELECT account, debit, credit, is_cancelled FROM `tabGL Entry`
            WHERE voucher_no=%s ORDER BY creation""", vn, as_dict=True)
        if not rows:
            print("GL|", vn, "| (kayit yok - sifir degerli islem)")
        for r in rows:
            print("GL|", vn, "|", dict(r))
    d = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00791",
        ["docstatus", "stock_entry_type", "owner", "creation"], as_dict=True)
    print("YENI_791|", dict(d) if d else None)
    d2 = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00792",
        ["docstatus", "stock_entry_type", "owner", "creation"], as_dict=True)
    print("YENI_792|", dict(d2) if d2 else None)
    print("QUEUE_GENEL|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())