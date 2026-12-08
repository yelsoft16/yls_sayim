import frappe

USER = "ayse@furisan.com"


def execute():
    print("NOW|", frappe.utils.now())
    u = frappe.db.get_value("User", USER, ["name", "enabled", "user_type"], as_dict=True)
    print("USER|", dict(u) if u else "YOK")
    print("ROLLER|", frappe.db.sql("""SELECT role FROM `tabHas Role` WHERE parent=%s AND parenttype='User'""",
        USER, as_dict=True))
    print("BOM_DOCPERM|", frappe.db.sql("""SELECT role, permlevel, `read`, `write`, `create`, `delete`,
        `submit`, `cancel`, `amend` FROM `tabDocPerm` WHERE parent='BOM' ORDER BY permlevel, role""", as_dict=True))
    print("BOM_CUSTOM|", frappe.db.sql("""SELECT role, permlevel, `read`, `write`, `create`, `delete`,
        `submit`, `cancel`, `amend` FROM `tabCustom DocPerm` WHERE parent='BOM'""", as_dict=True))
    print("BOM_ITEM_DOCPERM|", frappe.db.sql("""SELECT role, permlevel, `read`, `write`, `create`
        FROM `tabDocPerm` WHERE parent='BOM Item'""", as_dict=True))
    print("USER_PERM|", frappe.db.sql("SELECT * FROM `tabUser Permission` WHERE user=%s", USER, as_dict=True))
    # efektif kontrol
    import frappe.permissions as p
    for pt in ("read", "write", "create", "submit", "amend"):
        try:
            ok = p.has_permission("BOM", pt, user=USER)
        except Exception as e:
            ok = "HATA: " + repr(e)[:100]
        print("IZIN|", pt, "|", ok)