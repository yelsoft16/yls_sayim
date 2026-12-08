import frappe


def _se_dump(name):
    d = frappe.get_doc("Stock Entry", name)
    print(f"SE {name}| ds={d.docstatus} type={d.stock_entry_type} WO={d.work_order} "
          f"owner={d.owner} created={d.creation} posting={d.posting_date} "
          f"in={d.total_incoming_value} out={d.total_outgoing_value} diff={d.value_difference}")
    for it in d.items:
        print("   IT|", it.idx, "|", it.item_code, "|", it.qty, it.uom,
              "| b_rate:", it.basic_rate, "| amt:", it.amount, "| val_rate:", it.valuation_rate,
              "| s:", it.s_warehouse, "| t:", it.t_warehouse, "| batch:", it.batch_no)
    return d


def execute():
    print("NOW|", frappe.utils.now())

    print()
    print("### A) SE 00747")
    _se_dump("MAT-STE-2026-00747")

    print()
    print("### B) WO 371 + SE'leri")
    print("  WO|", frappe.db.get_value("Work Order", "MFG-WO-2026-00371",
        ["production_item", "qty", "produced_qty", "bom_no", "status", "docstatus", "creation"],
        as_dict=True))
    for r in frappe.db.sql(
            "SELECT name FROM `tabStock Entry` WHERE work_order='MFG-WO-2026-00371' ORDER BY creation",
            pluck=True):
        _se_dump(r)

    print()
    print("### C) MMK 0037 BOM listesi")
    for r in frappe.db.sql(
            """SELECT name, quantity, docstatus, is_active, is_default, creation, modified, owner
               FROM `tabBOM` WHERE item='MMK 0037' ORDER BY creation""", as_dict=True):
        print("  BOM|", r)

    print()
    print("### D) BOM-MMK 0037-005 detay")
    b = frappe.get_doc("BOM", "BOM-MMK 0037-005")
    print("  qty:", b.quantity, "rm:", b.raw_material_cost, "total:", b.total_cost,
          "created:", b.creation, "by:", b.owner)
    for bi in b.items:
        print("   BI|", bi.idx, bi.item_code, bi.qty, bi.uom, bi.rate, bi.amount)

    print()
    print("### E) MMK 0037 stock")
    print(" BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='MMK 0037'""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate,
                      valuation_rate, qty_after_transaction, warehouse, batch_no, creation
               FROM `tabStock Ledger Entry` WHERE item_code='MMK 0037' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print("  SLE|", r)
    print(" BATCH|", frappe.db.sql(
        """SELECT name, batch_qty, manufacturing_date FROM `tabBatch`
           WHERE item='MMK 0037' ORDER BY creation DESC LIMIT 8""", as_dict=True))

    print()
    print("### F) YMM 0018")
    print(" BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YMM 0018'""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate,
                      valuation_rate, qty_after_transaction, warehouse, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0018' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print("  SLE|", r)

    print()
    print("### G) SE 00698 (28.09 YMM 0020 +114)")
    _se_dump("MAT-STE-2026-00698")

    print()
    print("### H) YMM 0020 içeren tüm SE'ler")
    for r in frappe.db.sql(
            """SELECT DISTINCT sed.parent, se.docstatus, se.stock_entry_type, se.creation
               FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
               WHERE sed.item_code='YMM 0020' ORDER BY se.creation""", as_dict=True):
        print("  ", r)

    print()
    print("### I) YMM 0020 parti bazlı stok")
    for r in frappe.db.sql(
            """SELECT batch_no, warehouse, SUM(actual_qty) q FROM `tabStock Ledger Entry`
               WHERE item_code='YMM 0020' AND is_cancelled=0
               GROUP BY batch_no, warehouse ORDER BY batch_no""", as_dict=True):
        print("  ", r)

    print()
    print("### J) GL SE 00747")
    for r in frappe.db.sql(
            """SELECT account, debit, credit FROM `tabGL Entry`
               WHERE voucher_no='MAT-STE-2026-00747' ORDER BY account""", as_dict=True):
        print("  ", r)

    print()
    print("### K) BOM-YMM 0020-001 detay")
    b2 = frappe.get_doc("BOM", "BOM-YMM 0020-001")
    print("  qty:", b2.quantity, "rm:", b2.raw_material_cost, "total:", b2.total_cost)
    for bi in b2.items:
        print("   BI|", bi.idx, bi.item_code, bi.qty, bi.uom, bi.rate, bi.amount)

    print()
    print("### L) Bugün/dün YMM 0018-0020 aktivitesi")
    for r in frappe.db.sql(
            """SELECT DISTINCT sed.parent, sed.item_code, se.docstatus, se.stock_entry_type,
                      se.creation
               FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
               WHERE sed.item_code IN ('YMM 0018','YMM 0020') AND se.creation >= '2026-10-01'
               ORDER BY se.creation""", as_dict=True):
        print("  ", r)
    print("BITTI|", frappe.utils.now())