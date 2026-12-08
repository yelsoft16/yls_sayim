import frappe


def execute():
    print("NOW|", frappe.utils.now())
    d = frappe.db.get_value("Stock Entry", "MAT-STE-2026-00797",
        ["docstatus", "stock_entry_type", "purpose", "company", "owner", "creation", "modified",
         "posting_date", "posting_time", "work_order", "from_warehouse", "to_warehouse", "amended_from"],
        as_dict=True)
    print("DRAFT|", dict(d) if d else None)
    for r in frappe.db.sql("""SELECT idx, item_code, qty, uom, s_warehouse, t_warehouse,
        batch_no, use_serial_batch_fields, serial_and_batch_bundle, basic_rate, allow_zero_valuation_rate
        FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00797' ORDER BY idx""", as_dict=True):
        print("ROW|", dict(r))
    print("== DIGER AMB 0081 TASLAKLARI (tum doctype, docstatus=0) ==")
    for tbl, det in (("Stock Entry", "tabStock Entry Detail"),
                     ("Stock Reconciliation", "tabStock Reconciliation Item"),
                     ("Purchase Receipt", "tabPurchase Receipt Item"),
                     ("Purchase Invoice", "tabPurchase Invoice Item"),
                     ("Sales Invoice", "tabSales Invoice Item"),
                     ("Delivery Note", "tabDelivery Note Item")):
        try:
            rr = frappe.db.sql(f"""SELECT DISTINCT p.name, p.owner, p.creation FROM `tab{tbl}` p
                JOIN `{det}` d ON d.parent=p.name WHERE d.item_code='AMB 0081' AND p.docstatus=0
                ORDER BY p.creation DESC LIMIT 10""", as_dict=True)
            for x in rr:
                print("DR|", tbl, "|", dict(x))
        except Exception as e:
            print("ERR|", tbl, "|", repr(e)[:200])
    print("DONE|", frappe.utils.now())