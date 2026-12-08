import frappe


def execute():
    frappe.set_user("Administrator")
    from frappe.desk.query_report import run
    r = run(report_name="Ambalaj Stok Raporu", filters={"only_stock": 1}, ignore_prepared_report=True, are_default_filters=False)
    print("| ÖZET KARTLARI |", [(x.get("label"), x.get("value")) for x in (r.get("report_summary") or [])])
    res = r.get("result") or []
    print("| SATIR |", len(res))
    print("| İLK 3 |")
    for x in res[:3]:
        print("|", x)
    print("| SON 3 |")
    for x in res[-3:]:
        print("|", x)
    print("| KOLONLAR |", [(c.get("label"), c.get("fieldname"), c.get("fieldtype")) for c in r.get("columns") or []])
    return {}