import frappe


def execute():
    print("NOW|", frappe.utils.now())
    for r in frappe.db.sql("""SELECT se.name, se.posting_date, se.stock_entry_type, d.s_warehouse,
        d.t_warehouse, d.qty FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.docstatus=1 AND d.s_warehouse IS NOT NULL
          AND se.stock_entry_type != 'Manufacture' ORDER BY se.posting_date""", as_dict=True):
        print("DIGER|", dict(r))