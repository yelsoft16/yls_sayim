import frappe


def execute():
    for v in ("MAT-STE-2026-00152", "MAT-STE-2026-00280", "MAT-STE-2026-00282"):
        h = frappe.db.get_value("Stock Entry", v, ["stock_entry_type", "purpose", "work_order",
            "docstatus", "owner", "posting_date"], as_dict=True)
        print("FIS|", v, "|", dict(h) if h else "YOK")
        for d in frappe.db.sql("""SELECT idx, item_code, qty, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", v, as_dict=True):
            print("   SATIR|", dict(d))