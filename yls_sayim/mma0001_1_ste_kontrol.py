import frappe


def execute():
    for ste in ["MAT-STE-2026-00499", "MAT-STE-2026-00476", "MAT-STE-2026-00492"]:
        r = frappe.db.sql(
            "SELECT name, stock_entry_type, posting_date, docstatus, purpose FROM `tabStock Entry` WHERE name=%s",
            ste,
            as_dict=True,
        )
        print("STE|", r)