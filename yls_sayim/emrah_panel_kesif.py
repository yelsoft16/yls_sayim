import frappe


def execute():
    print("### WORKSPACE / PAGE ARAMA")
    for r in frappe.db.sql("SELECT name, label, module, public, is_hidden, sequence_id FROM `tabWorkspace` WHERE name LIKE '%%Emrah%%' OR label LIKE '%%Emrah%%'", as_dict=True):
        print("| WS |", r)
    for r in frappe.db.sql("SELECT name, title, module, is_standard FROM `tabPage` WHERE name LIKE '%%Emrah%%' OR title LIKE '%%Emrah%%'", as_dict=True):
        print("| PAGE |", r)

    print()
    print("### WORKSPACE LİNKLERİ (Hammadde geçen)")
    for r in frappe.db.sql(
        "SELECT parent, parenttype, label, link_type, link_to, type, idx FROM `tabWorkspace Link` WHERE label LIKE '%%Hammadde%%' OR link_to LIKE '%%Hammadde%%' ORDER BY parent, idx",
        as_dict=True):
        print("|", r)

    print()
    print("### WORKSPACE SHORTCUT (Hammadde geçen)")
    for r in frappe.db.sql(
        "SELECT parent, label, link_to, type, doc_view, idx FROM `tabWorkspace Shortcut` WHERE label LIKE '%%Hammadde%%' OR link_to LIKE '%%Hammadde%%' ORDER BY parent, idx",
        as_dict=True):
        print("|", r)

    print()
    print("### WORKSPACE SIDEBAR (Hammadde geçen)")
    try:
        for r in frappe.db.sql(
            "SELECT parent, label, link_to, type, idx FROM `tabWorkspace Sidebar Item` WHERE label LIKE '%%Hammadde%%' ORDER BY parent, idx",
            as_dict=True):
            print("|", r)
    except Exception as e:
        print("| sidebar tablo yok:", e)

    print()
    print("### TÜM WORKSPACE'LER")
    for r in frappe.db.sql("SELECT name, label, public, is_hidden FROM `tabWorkspace` ORDER BY name", as_dict=True):
        print("|", r["name"], "|", r["label"], "| public:", r["public"], "| hidden:", r["is_hidden"])
    return {}