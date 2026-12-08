import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print()
    print("== 1) 750 satirlari ve bundle linkleri ==")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00750")
    print("750| ds:", d.docstatus, "| WO:", d.work_order, "| pd:", d.posting_date)
    for it in d.items:
        print("   ROW|", it.idx, "|", it.item_code, "| q:", it.qty, "| s:", it.s_warehouse,
              "| t:", it.t_warehouse, "| bundle:", it.serial_and_batch_bundle)

    print()
    print("== 2) amendment zincirleri ==")
    for ref in ("MAT-STE-2026-00750", "MAT-STE-2026-00739", "MAT-STE-2026-00747",
                "MAT-STE-2026-00698", "MAT-STE-2026-00700"):
        rows = frappe.db.sql(
            "SELECT name, docstatus FROM `tabStock Entry` WHERE amended_from=%s", ref, as_dict=True)
        print("  ", ref, "->", rows)

    print()
    print("== 3) submitli olmayan SABB'ler (01.10 sonrasi) ==")
    for r in frappe.db.sql(
            """SELECT name, voucher_no, docstatus, is_cancelled, type_of_transaction, total_qty, creation
               FROM `tabSerial and Batch Bundle` WHERE docstatus != 1 AND creation >= '2026-10-01'
               ORDER BY creation DESC""", as_dict=True):
        print("  ", r)

    print()
    print("== 4) Bin son durum ==")
    for kod in ("YMM 0018", "YMM 0012", "YMM 0020"):
        print("  ", kod, "->", frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", kod, as_dict=True))

    print()
    print("== 5) YMM 0020 SLE zinciri ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      stock_value_difference, qty_after_transaction
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0020' AND is_cancelled=0
               ORDER BY posting_date, posting_time, creation""", as_dict=True):
        print("  ", r)

    print()
    print("== 6) YMM 0012 SLE zinciri ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      stock_value_difference, qty_after_transaction
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0012' AND is_cancelled=0
               ORDER BY posting_date, posting_time, creation""", as_dict=True):
        print("  ", r)

    print()
    print("== 7) WO durumlari ==")
    for wo in ("MFG-WO-2026-00354", "MFG-WO-2026-00370", "MFG-WO-2026-00371", "MFG-WO-2026-00374"):
        print("  ", wo, frappe.db.get_value(
            "Work Order", wo, ["production_item", "status", "qty", "produced_qty"], as_dict=True))

    print()
    print("== 8) Repost kuyrugu ==")
    print("  ", frappe.db.sql(
        """SELECT name, item_code, status FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress') ORDER BY creation DESC LIMIT 10""", as_dict=True))

    print()
    print("== 9) Hatalar (03.10 17:05 sonrasi) ==")
    errs = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error,'\n',' | '),150) e FROM `tabError Log`
           WHERE creation >= '2026-10-03 17:05:00' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    for r in errs:
        print("  ", r["creation"], "|", r["e"][:140])
    if not errs:
        print("   (temiz)")

    print()
    print("== 10) 750 degerleri ==")
    print("  in:", d.total_incoming_value, "| out:", d.total_outgoing_value, "| diff:", d.value_difference)

    print()
    print("DONE|", frappe.utils.now())