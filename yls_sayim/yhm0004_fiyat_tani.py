import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "YHM 0004"

    print("== 1) KART ==")
    print("  ", frappe.db.get_value("Item", kod,
        ["item_name", "stock_uom", "last_purchase_rate", "valuation_rate", "has_batch_no"], as_dict=True))

    print("== 2) BIN ==")
    for r in frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True):
        print("  ", r)

    print("== 3) SLE giriş fiyat geçmişi (incoming_rate>0) ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate,
                      valuation_rate, warehouse
               FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
                 AND actual_qty > 0 ORDER BY creation DESC LIMIT 15""", kod, as_dict=True):
        print("  ", r)

    print("== 4) Purchase Receipt satırları ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.supplier, c.qty, c.rate, c.amount
               FROM `tabPurchase Receipt Item` c JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 10""",
            kod, as_dict=True):
        print("  ", r)

    print("== 5) Purchase Invoice satırları ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.supplier, c.qty, c.rate FROM `tabPurchase Invoice Item` c
               JOIN `tabPurchase Invoice` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=1 ORDER BY p.posting_date DESC LIMIT 10""",
            kod, as_dict=True):
        print("  ", r)

    print("== 6) Item Price ==")
    for r in frappe.db.sql(
            """SELECT price_list, price_list_rate, batch_no FROM `tabItem Price`
               WHERE item_code=%s ORDER BY modified DESC LIMIT 10""", kod, as_dict=True):
        print("  ", r)

    print("== 7) BOM satırı (hedef) ==")
    for r in frappe.db.sql(
            """SELECT name, parent, idx, item_code, qty, rate, amount, uom
               FROM `tabBOM Item` WHERE parent='BOM-YMM 0019-002'""", as_dict=True):
        print("  ", r)

    print("== 8) BOM başlık ==")
    print("  ", frappe.db.get_value("BOM", "BOM-YMM 0019-002",
        ["docstatus", "is_active", "is_default", "rm_cost_as_per", "total_cost",
         "raw_material_cost", "quantity"], as_dict=True))