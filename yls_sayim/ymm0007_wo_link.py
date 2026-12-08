import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== SON MME 0013 URETIM FISLERI ==")
    for r in frappe.db.sql("""SELECT name, work_order, posting_date, docstatus FROM `tabStock Entry`
        WHERE work_order IN ('MFG-WO-2026-00434','MFG-WO-2026-00435','MFG-WO-2026-00360','MFG-WO-2026-00358')
        ORDER BY creation DESC LIMIT 8""", as_dict=True):
        print("SE|", dict(r))
        for d in frappe.db.sql("""SELECT idx, item_code, qty, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True):
            if d["item_code"] in ("YMM 0007", "MME 0013"):
                print("   ROW|", dict(d))
    print("== YMM 0007'NIN SON URETIM GIRISLERI (kaynak WO) ==")
    for r in frappe.db.sql("""SELECT se.name, se.work_order, se.posting_date, d.qty, d.t_warehouse
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='YMM 0007' AND se.stock_entry_type='Manufacture' AND se.docstatus=1
          AND d.t_warehouse IS NOT NULL
        ORDER BY se.posting_date DESC LIMIT 8""", as_dict=True):
        print("IN|", dict(r))
    print("DONE|", frappe.utils.now())