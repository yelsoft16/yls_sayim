import frappe


def execute():
    print("### DASHBOARD CHART chart_type OPTIONS")
    for r in frappe.db.sql(
        "SELECT column_name, column_type FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabDashboard Chart' AND column_name='chart_type'", as_dict=True):
        print("|", r)
    import json
    meta = frappe.get_meta("Dashboard Chart")
    f = meta.get_field("chart_type")
    print("| options:", f.options if f else None)

    print()
    print("### WORKSPACE CHART KOLONLARI")
    for r in frappe.db.sql("SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabWorkspace Chart' ORDER BY ordinal_position", as_dict=True):
        print("|", r["column_name"])
    print("### WORKSPACE NUMBER CARD KOLONLARI")
    for r in frappe.db.sql("SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabWorkspace Number Card' ORDER BY ordinal_position", as_dict=True):
        print("|", r["column_name"])

    print()
    print("### ÖRNEK: Buying WORKSPACE CONTENT (number_card / chart blokları)")
    d = frappe.db.sql("SELECT content FROM `tabWorkspace` WHERE name='Buying'", as_dict=True)[0]["content"]
    import json as j
    blocks = j.loads(d)
    for b in blocks:
        if b.get("type") in ("number_card", "chart"):
            print("|", b)
    print()
    print("### ÖRNEK: Buying number_cards & charts child rows")
    for r in frappe.db.sql("SELECT * FROM `tabWorkspace Number Card` WHERE parent='Buying'", as_dict=True):
        print("| NC |", {k: v for k, v in r.items() if k in ("number_card_name", "label", "col", "idx")})
    for r in frappe.db.sql("SELECT * FROM `tabWorkspace Chart` WHERE parent='Buying'", as_dict=True):
        print("| CH |", {k: v for k, v in r.items() if k in ("chart_name", "label", "col", "idx")})

    print()
    print("### MEVCUT DASHBOARD CHART ÖRNEKLERİ")
    for r in frappe.db.sql("SELECT name, chart_name, chart_type, report_name, use_report_chart, is_public, timespan FROM `tabDashboard Chart` LIMIT 10", as_dict=True):
        print("|", r)
    return {}