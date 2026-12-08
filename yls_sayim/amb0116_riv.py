import frappe


def execute():
    print("NOW|", frappe.utils.now())
    qs = frappe.db.sql("""SELECT name, item_code, status, owner, creation FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True)
    print("QUEUED_N|", len(qs))
    for q in qs:
        d = frappe.db.sql("SELECT * FROM `tabRepost Item Valuation` WHERE name=%s", q.name, as_dict=True)
        print("DETAY|", q.name, "|", dict(d[0]) if d else None)
    print("DONE|", frappe.utils.now())