import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) BOM-YMM 0019-002 maliyet yöntemi ==")
    for r in frappe.db.sql(
            """SELECT name, item, quantity, rm_cost_as_per, raw_material_cost, total_cost,
                      operating_cost, modified
               FROM `tabBOM` WHERE name='BOM-YMM 0019-002'""", as_dict=True):
        print("  ", r)

    print()
    print("== 2) YHM 0004 kullanan TÜM BOM'lar ==")
    for r in frappe.db.sql(
            """SELECT bi.parent, b.item, b.docstatus, b.is_active, b.is_default,
                      b.rm_cost_as_per, bi.qty, bi.rate, bi.amount, b.modified
               FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
               WHERE bi.item_code='YHM 0004' ORDER BY bi.parent""", as_dict=True):
        print("  ", r)

    print()
    print("== 3) MAT-STE-2026-00737 (stok değerini şişiren fiş?) ==")
    h = frappe.db.sql(
        """SELECT name, docstatus, stock_entry_type, purpose, owner, creation, modified_by,
                  work_order, remarks, posting_date, total_incoming_value
           FROM `tabStock Entry` WHERE name='MAT-STE-2026-00737'""", as_dict=True)
    print("HDR|", h)
    for it in frappe.db.sql(
            """SELECT idx, item_code, qty, uom, basic_rate, amount, valuation_rate,
                      s_warehouse, t_warehouse, batch_no, use_serial_batch_fields
               FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00737' ORDER BY idx""", as_dict=True):
        print("  IT|", it)
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.type_of_transaction, sbe.item_code, sbe.batch_no, sbe.qty
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-STE-2026-00737'""", as_dict=True):
        print("  SABB|", r)

    print()
    print("== 4) YHM 0004 TÜM SLE (kronolojik, son 25) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate,
                      valuation_rate, qty_after_transaction, warehouse
               FROM `tabStock Ledger Entry` WHERE item_code='YHM 0004' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("  ", r)

    print()
    print("== 5) YHM 0004 kart & fiyat ==")
    print("  CARD|", frappe.db.get_value("Item", "YHM 0004",
        ["item_name", "last_purchase_rate", "valuation_rate", "has_batch_no", "stock_uom"], as_dict=True))
    for r in frappe.db.sql(
            """SELECT price_list, price_list_rate FROM `tabItem Price` WHERE item_code='YHM 0004'""",
            as_dict=True):
        print("  IP|", r)

    print()
    print("== 6) YHM 0004 sadece Bin ==")
    for r in frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE item_code='YHM 0004'""", as_dict=True):
        print("  ", r)