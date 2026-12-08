import frappe


def execute():
    print("NOW|", frappe.utils.now())
    try:
        r = frappe.db.get_value("Item", "AMB 0082", "allow_zero_valuation_rate")
        print("ITEM_AZ|", r)
    except Exception as e:
        print("ITEM_ERR|", repr(e)[:150])
    for r in frappe.db.sql("""SELECT name, allow_zero_valuation_rate z, basic_rate, basic_amount, qty
        FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00788'""", as_dict=True):
        print("E788D|", dict(r))
    for r in frappe.db.sql("""SELECT name, allow_zero_valuation_rate z, basic_rate, basic_amount, qty
        FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00789'""", as_dict=True):
        print("E789D|", dict(r))
    # ayni kaleme ait diger son giris fisleri (bayrak kullanimi var mi)
    for r in frappe.db.sql("""SELECT d.parent, d.allow_zero_valuation_rate z, d.basic_rate, d.creation, se.docstatus
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='AMB 0082' ORDER BY d.creation DESC LIMIT 10""", as_dict=True):
        print("SON|", dict(r))
    print("DONE|", frappe.utils.now())