import frappe


def execute():
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabWork Order`", as_dict=True)
    dates = [c["Field"] for c in cols if "date" in c["Field"].lower() or "time" in c["Field"].lower() or c["Field"] == "creation"]
    print("WO_DATE_COLUMNS:", dates)
    sample = frappe.db.sql(
        "SELECT name, creation, COALESCE(planned_start_date, '') AS pstart FROM `tabWork Order` WHERE production_item = 'MM\u015e 0001' ORDER BY creation DESC LIMIT 5",
        as_dict=True,
    )
    for r in sample:
        print(r)