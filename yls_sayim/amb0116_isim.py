import frappe


def execute():
    print("== -20260430 partileri (donusum konvansiyonu) ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation FROM `tabBatch`
        WHERE name LIKE '%%-20260430' ORDER BY creation DESC LIMIT 30""", as_dict=True):
        print("B430|", dict(r))
    print("== AMB 009x/010x/011x partileri ==")
    for r in frappe.db.sql("""SELECT name, item, batch_qty, creation FROM `tabBatch`
        WHERE item LIKE 'AMB 009%%' OR item LIKE 'AMB 010%%' OR item LIKE 'AMB 011%%'
        ORDER BY creation DESC LIMIT 40""", as_dict=True):
        print("BAMB|", dict(r))
    print("== AMB 0116 donusum partisi var mi? ==", frappe.db.exists("Batch", "AMB 0116-20260430"))
    print("DONE")