import frappe


def execute():
    print("### WORKSPACE LİNKLERİ — Emrah Bey Paneli")
    for r in frappe.db.sql(
        "SELECT parent, label, link_type, link_to, type, idx, hidden, onboard, is_query_report FROM `tabWorkspace Link` WHERE parent LIKE '%%Emrah%%' ORDER BY parent, idx",
        as_dict=True):
        print("|", r["parent"], "| idx:", r["idx"], "|", r["label"], "| type:", r["type"], "| link_type:", r["link_type"], "| to:", r["link_to"], "| hidden:", r["hidden"])

    print()
    print("### WORKSPACE SHORTCUT — Emrah Bey Paneli")
    for r in frappe.db.sql(
        "SELECT parent, label, link_to, type, doc_view, idx FROM `tabWorkspace Shortcut` WHERE parent LIKE '%%Emrah%%' ORDER BY parent, idx",
        as_dict=True):
        print("|", r["parent"], "| idx:", r["idx"], "|", r["label"], "| type:", r["type"], "| to:", r["link_to"], "| view:", r["doc_view"])

    print()
    print("### WORKSPACE SIDEBAR ITEM — Emrah")
    try:
        for r in frappe.db.sql(
            "SELECT parent, label, link_to, type, idx, section_break FROM `tabWorkspace Sidebar Item` WHERE parent LIKE '%%Emrah%%' OR label LIKE '%%Hammadde%%' ORDER BY parent, idx",
            as_dict=True):
            print("|", r)
    except Exception as e:
        print("| sidebar:", e)

    print()
    print("### WORKSPACE 'Emrah Bey Paneli' TÜM ALANLARI")
    d = frappe.db.sql("SELECT * FROM `tabWorkspace` WHERE name='Emrah Bey Paneli'", as_dict=True)[0]
    for k, v in d.items():
        if k in ("content", "charts", "number_cards", "quick_lists", "custom_blocks", "links", "shortcuts", "roles"):
            print(f"--- {k} ({len(str(v))}) ---")
            print(str(v)[:4000])
        else:
            print(f"| {k} = {v}")

    print()
    print("### ROL / YETKİ (Workspace Roles)")
    try:
        for r in frappe.db.sql("SELECT parent, role FROM `tabWorkspace Role` WHERE parent LIKE '%%Emrah%%'", as_dict=True):
            print("|", r["parent"], "|", r["role"])
    except Exception as e:
        print("| ws role:", e)
    print("### REPORT ROLES — Hammadde Stok Raporu")
    for r in frappe.db.sql("SELECT parent, role FROM `tabReport Role` WHERE parent IN ('Hammadde Stok Raporu','Ambalaj Stok Raporu')", as_dict=True):
        print("|", r["parent"], "|", r["role"])

    print()
    print("### ROL LİSTESİ (Emrah/Empati varsa)")
    for r in frappe.db.sql("SELECT name FROM `tabRole` WHERE name LIKE '%%Emrah%%' OR name LIKE '%%Panel%%' OR name LIKE '%%Empati%%'", as_dict=True):
        print("|", r["name"])
    return {}