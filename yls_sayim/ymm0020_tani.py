import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) YMM 0020 kart ==")
    print("  ", frappe.db.get_value("Item", "YMM 0020",
        ["item_name", "item_group", "stock_uom", "has_batch_no", "valuation_rate",
         "last_purchase_rate", "disabled", "modified"], as_dict=True))

    print("== 2) YMM 0020 BOM'ları ==")
    for r in frappe.db.sql(
            """SELECT name, item, quantity, docstatus, is_active, is_default, rm_cost_as_per,
                      raw_material_cost, total_cost, modified, modified_by, creation, owner
               FROM `tabBOM` WHERE item='YMM 0020' OR name LIKE '%YMM 0020%' ORDER BY creation""",
            as_dict=True):
        print("  BOM|", r)
        for bi in frappe.db.sql(
                """SELECT idx, item_code, item_name, qty, uom, rate, amount
                   FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True):
            print("     BI|", bi)

    print("== 3) YMM 0020'yi kullanan BOM'lar ==")
    for r in frappe.db.sql(
            """SELECT bi.parent, b.item AS fg, b.docstatus, b.is_default, bi.qty, bi.rate
               FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
               WHERE bi.item_code='YMM 0020' ORDER BY bi.parent""", as_dict=True):
        print("  ", r)

    print("== 4) Bugünkü üretim (02.10.2026) - KİRAZ/ŞEKERLEME/MMD/YMM 0020 ==")
    for r in frappe.db.sql(
            """SELECT se.name, se.docstatus, se.stock_entry_type, se.work_order, se.owner,
                      se.creation, se.posting_date
               FROM `tabStock Entry` se
               WHERE se.posting_date='2026-10-02' OR se.creation >= '2026-10-02 00:00:00'
               ORDER BY se.creation DESC LIMIT 40""", as_dict=True):
        print("  SE|", r)
        for it in frappe.db.sql(
                """SELECT item_code, qty, uom, basic_rate, amount, s_warehouse, t_warehouse
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True):
            if any(k in (it["item_code"] or "") for k in ["KİRAZ", "ŞEKER", "YMM 0020"]) or r["work_order"]:
                print("     IT|", it)

    print("== 5) Kiraz şekerleme ürünleri ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, has_batch_no, valuation_rate
               FROM `tabItem` WHERE (item_name LIKE '%KİRAZ%' OR item_name LIKE '%ŞEKERLEME%')
                 AND (item_name LIKE '%ŞEKERLEME%' OR item_name LIKE '%ŞEKER%')
               ORDER BY name LIMIT 30""", as_dict=True):
        print("  ITEM|", r)

    print("== 6) YMM 0020 stok & parti ==")
    print("  BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YMM 0020' AND (actual_qty != 0 OR stock_value != 0)""", as_dict=True))
    print("  BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, manufacturing_date, creation FROM `tabBatch`
           WHERE item='YMM 0020' ORDER BY creation""", as_dict=True))
    print("  SLE|")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate,
                      valuation_rate, qty_after_transaction, warehouse
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0020' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print("     ", r)

    print("== 7) Bugünkü Work Order'lar ==")
    for r in frappe.db.sql(
            """SELECT name, production_item, qty, produced_qty, status, docstatus,
                      creation, owner, modified
               FROM `tabWork Order`
               WHERE creation >= '2026-10-01 12:00:00' OR modified >= '2026-10-02 00:00:00'
               ORDER BY creation DESC LIMIT 25""", as_dict=True):
        print("  WO|", r)
    print("DONE|", frappe.utils.now())