import frappe


def execute():
    cols = [r["column_name"] for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabGL Entry' ORDER BY ordinal_position", as_dict=True)]
    print("| GL KOLONLARI |", ", ".join(cols))
    return {}