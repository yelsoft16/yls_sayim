import frappe


def execute():
    print("### MEVCUT RAPOR VAR MI?")
    for nm in ("Günlük Genel Gider Raporu", "Günlük Genel Gider"):
        print("|", nm, "| Report:", frappe.db.exists("Report", nm))

    print()
    print("### NUMBER CARD KOLONLARI")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabNumber Card' ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])

    print()
    print("### MEVCUT NUMBER CARD'LAR")
    for r in frappe.db.sql("SELECT name, label, type, document_type, function, method FROM `tabNumber Card` ORDER BY name", as_dict=True):
        print("|", r)

    print()
    print("### WORKSPACE CHILD TABLOLARI")
    for r in frappe.db.sql(
        "SELECT table_name FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name LIKE 'tabWorkspace%' AND table_name LIKE '%%Card%%' OR table_name LIKE 'tabWorkspace%%Chart%%'",
        as_dict=True):
        print("|", r["table_name"])
    for r in frappe.db.sql(
        "SELECT table_name FROM information_schema.tables WHERE table_schema=DATABASE() AND table_name IN ('tabWorkspace Number Card','tabWorkspace Chart','tabWorkspace Custom Block','tabWorkspace Quick List')",
        as_dict=True):
        print("| T |", r["table_name"])

    print()
    print("### DASHBOARD CHART KOLONLARI")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabDashboard Chart' ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])

    print()
    print("### DASHBOARD CHART SOURCE VAR MI?")
    try:
        for r in frappe.db.sql("SELECT name, source_name, module FROM `tabDashboard Chart Source` ORDER BY name", as_dict=True):
            print("|", r)
    except Exception as e:
        print("| yok:", str(e)[:100])

    print()
    print("### MEVCUT WORKSPACE'LERDE NUMBER CARD / CHART KULLANIMI")
    for r in frappe.db.sql("SELECT name, content FROM `tabWorkspace` WHERE content LIKE '%%number_card%%' OR content LIKE '%%chart%%' LIMIT 5", as_dict=True):
        print("|", r["name"], "| number_card:", "number_card" in (r["content"] or ""), "| chart:", '"chart"' in (r["content"] or ""))
    return {}