import frappe


def execute():
    print("### WORKSPACE SIDEBAR ITEM KOLONLARI")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabWorkspace Sidebar Item' ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])

    print()
    print("### SIDEBAR KAYITLARI (Emrah)")
    try:
        for r in frappe.db.sql("SELECT * FROM `tabWorkspace Sidebar Item` WHERE parent LIKE '%%Emrah%%' ORDER BY parent, idx", as_dict=True):
            print("|", {k: v for k, v in r.items() if k in ("parent", "label", "link_to", "type", "idx", "child")})
    except Exception as e:
        print("| hata:", e)

    print()
    print("### WORKSPACE SIDEBAR (Emrah)")
    try:
        for r in frappe.db.sql("SELECT name, title, for_user, app FROM `tabWorkspace Sidebar` WHERE name LIKE '%%Emrah%%' OR title LIKE '%%Emrah%%'", as_dict=True):
            print("|", r)
    except Exception as e:
        print("| hata:", e)

    print()
    print("### ADMIN PANEL CONTENT (Stok bölümü)")
    d = frappe.db.sql("SELECT content FROM `tabWorkspace` WHERE name='Emrah Bey Paneli (Admin)'", as_dict=True)[0]
    print(d["content"])
    return {}