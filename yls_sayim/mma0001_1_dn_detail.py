import frappe


def execute():
    for dn, suff in [("MAT-DN-2026-00432", ""), ("MAT-DN-2026-00432-1", "-1"), ("MAT-DN-2026-00435", "")]:
        r = frappe.db.sql(
            """SELECT name, customer, customer_name, posting_date, docstatus, is_return, amended_from
               FROM `tabDelivery Note` WHERE name=%s""",
            dn,
            as_dict=True,
        )
        rows = frappe.db.sql(
            """SELECT item_code, batch_no, qty, docstatus
               FROM `tabDelivery Note Item` WHERE parent=%s""",
            dn,
            as_dict=True,
        )
        print("DN|", dn, r)
        for x in rows:
            print("   |", x.item_code, "|batch=", x.batch_no, "|qty=", x.qty, "|ds=", x.docstatus)