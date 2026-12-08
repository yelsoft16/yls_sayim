import frappe


def execute():
    frappe.set_user("Administrator")
    print("### WORKSPACE'LER")
    for r in frappe.db.sql("SELECT name, for_user, public, is_hidden, module, content FROM `tabWorkspace` WHERE name LIKE '%%Emrah%%'", as_dict=True):
        print("|", r["name"], "| for_user:", r["for_user"], "| public:", r["public"], "| hidden:", r["is_hidden"], "| modül:", r["module"])
        print("   content:", (r["content"] or "")[:600])

    print()
    print("### REPORT ROLE TABLOSU")
    print("| tabHas Role var mı:", frappe.db.table_exists("Has Role"))
    for r in frappe.db.sql(
        "SELECT parent, role FROM `tabHas Role` WHERE parent IN ('Hammadde Stok Raporu','Ambalaj Stok Raporu','Kritik Stok ve Tükenme Riski Raporu') ORDER BY parent",
        as_dict=True):
        print("|", r["parent"], "|", r["role"])

    print()
    print("### REPORT DOC — roles alanı")
    for ad in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu"):
        d = frappe.get_doc("Report", ad)
        print("|", ad, "| roles:", [(x.role) for x in (d.roles or [])], "| disabled:", d.disabled)

    print()
    print("### KULLANICI: emrah@furisan.com")
    u = frappe.db.sql("SELECT name, full_name, enabled, user_type FROM `tabUser` WHERE name='emrah@furisan.com'", as_dict=True)
    print("|", u)
    for r in frappe.db.sql("SELECT role FROM `tabHas Role` WHERE parent='emrah@furisan.com' ORDER BY role", as_dict=True):
        print("|   rol:", r["role"])

    print()
    print("### YETKİ TESTLERİ (emrah)")
    frappe.set_user("emrah@furisan.com")
    for doctype in ("Item", "Report", "Workspace"):
        try:
            print("|", doctype, "read:", frappe.has_permission(doctype, "read"))
        except Exception as e:
            print("|", doctype, "hata:", e)
    for ad in ("Hammadde Stok Raporu", "Ambalaj Stok Raporu"):
        try:
            d = frappe.get_doc("Report", ad)
            print("|", ad, "| is_permitted:", d.is_permitted())
        except Exception as e:
            print("|", ad, "hata:", e)
    frappe.set_user("Administrator")

    print()
    print("### WORKSPACE SHORTCUT KOLONLARI")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabWorkspace Shortcut' ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])
    return {}