import frappe


def execute():
    for dn in ["MAT-DN-2026-00435", "MAT-DN-2026-00432"]:
        r = frappe.db.sql(
            """SELECT name, customer, posting_date, docstatus, is_return
               FROM `tabDelivery Note` WHERE name=%s""",
            dn,
            as_dict=True,
        )
        print("DN|", dn, r)
        rows = frappe.db.sql(
            """SELECT item_code, batch_no, qty, delivered_qty, docstatus
               FROM `tabDelivery Note Item` WHERE parent=%s""",
            dn,
            as_dict=True,
        )
        for x in rows:
            print("   SATIR|", x.item_code, "|batch=", x.batch_no, "|qty=", x.qty, "|docstatus=", x.docstatus)