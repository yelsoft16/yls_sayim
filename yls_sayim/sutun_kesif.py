import frappe


def execute():
    for tbl in ["tabStock Entry Detail", "tabStock Ledger Entry"]:
        cols = frappe.db.sql(f"SHOW COLUMNS FROM `{tbl}`", as_dict=True)
        names = [c["Field"] for c in cols]
        interesting = [n for n in names if "rate" in n.lower() or "amount" in n.lower() or "value" in n.lower() or "qty" in n.lower() or "cost" in n.lower()]
        print(tbl, "->", interesting)