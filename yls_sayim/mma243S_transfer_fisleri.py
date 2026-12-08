import frappe


def execute():
    for ste in ["MAT-STE-2026-00515", "MAT-STE-2026-00527", "MAT-STE-2026-00513"]:
        h = frappe.db.sql(
            """SELECT name, stock_entry_type, purpose, posting_date, docstatus, work_order, owner
               FROM `tabStock Entry` WHERE name=%s""",
            ste,
            as_dict=True,
        )
        print("STE|", h)
        det = frappe.db.sql(
            """SELECT item_code, s_warehouse, t_warehouse, qty, batch_no, transfer_qty
               FROM `tabStock Entry Detail` WHERE parent=%s""",
            ste,
            as_dict=True,
        )
        for d in det:
            print("  |", d.item_code, "|s=", d.s_warehouse, "|t=", d.t_warehouse,
                  "|q=", d.qty, "|batch=", d.batch_no)