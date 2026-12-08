import frappe


def execute():
    print("NOW|", frappe.utils.now())
    rows = frappe.db.sql("""SELECT name, item_code, status, creation FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation DESC LIMIT 30""", as_dict=True)
    print("RIV_ACIK|", len(rows))
    for r in rows:
        print("RIV|", dict(r))
    for r in frappe.db.sql("""SELECT name, status, creation FROM `tabRepost Item Valuation`
        WHERE item_code='AMB 0116' ORDER BY creation DESC LIMIT 5""", as_dict=True):
        print("RIV116|", dict(r))
    print("DONE|", frappe.utils.now())