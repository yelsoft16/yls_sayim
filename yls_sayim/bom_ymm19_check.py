import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== BOM-YMM 0019-002 güncel ==")
    b = frappe.db.sql(
        """SELECT name, quantity, docstatus, is_active, is_default, modified, modified_by, total_cost
           FROM `tabBOM` WHERE name='BOM-YMM 0019-002'""", as_dict=True)
    print("  ", b)
    for r in frappe.db.sql(
            """SELECT idx, item_code, item_name, qty, uom, rate, amount
               FROM `tabBOM Item` WHERE parent='BOM-YMM 0019-002' ORDER BY idx""", as_dict=True):
        print("   BI|", r)

    print()
    print("== YMM 0019 için tüm BOM'lar ==")
    for r in frappe.db.sql(
        """SELECT name, quantity, docstatus, is_active, is_default, modified
           FROM `tabBOM` WHERE item='YMM 0019' ORDER BY creation""", as_dict=True):
        print("  ", r)

    print()
    print("== YHM 0004 / YHM 0001 fiyat ==")
    for kod in ["YHM 0004", "YHM 0001"]:
        print("  ", kod, "|", frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True))

    print()
    print("== MFG-WO-2026-00370 nihai durum ==")
    print("  ", frappe.db.sql(
        """SELECT name, status, produced_qty, modified FROM `tabWork Order`
           WHERE name='MFG-WO-2026-00370'""", as_dict=True))

    print()
    print("== MAT-STE-2026-00739 nihai ==")
    print("  ", frappe.db.sql(
        """SELECT name, docstatus, purpose, company, posting_date, total_incoming_value,
                  total_outgoing_value, value_difference
           FROM `tabStock Entry` WHERE name='MAT-STE-2026-00739'""", as_dict=True))