import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== AMB 0116 RECO-00142 DETAY ==")
    for r in frappe.db.sql("""SELECT idx, item_code, warehouse, batch_no, qty, valuation_rate
        FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00142' ORDER BY idx""", as_dict=True):
        print("ROW|", dict(r))
    d = frappe.db.get_value("Stock Reconciliation", "MAT-RECO-2026-00142",
        ["docstatus", "owner", "creation", "modified"], as_dict=True)
    print("RECO|", dict(d))
    print("== AMB 0116 SABB ==")
    for r in frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sabb.voucher_type, sabb.docstatus,
        sabb.is_cancelled, sbe.batch_no, sbe.qty FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code='AMB 0116' ORDER BY sabb.creation""", as_dict=True):
        print("SABB|", dict(r))
    print("== UC KALEM OZET ==")
    for kod in ("AMB 0091", "AMB 0116", "AMB 0117"):
        hb = frappe.db.get_value("Item", kod, "has_batch_no")
        bins = frappe.db.sql("SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod, as_dict=True)
        bt = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True)
        print("OZET|", kod, "| hb=", hb, "| bin=", bins, "| batch=", bt)
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("DONE|", frappe.utils.now())