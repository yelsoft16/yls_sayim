import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) WO 374 detay ==")
    wo = frappe.get_doc("Work Order", "MFG-WO-2026-00374")
    print("WO|", wo.name, "|", wo.production_item, "| qty:", wo.qty, "| produced:", wo.produced_qty,
          "| status:", wo.status, "| ds:", wo.docstatus, "| bom:", wo.bom_no,
          "| created:", wo.creation, "| owner:", wo.owner)
    for it in wo.required_items:
        print("  RI|", it.item_code, "|", it.required_qty, it.stock_uom,
              "| wh:", it.source_warehouse, "| transferred:", it.transferred_qty, "| consumed:", it.consumed_qty)

    print()
    print("== 2) 750'nin SABB'leri (submitli) ==")
    for r in frappe.db.sql(
            """SELECT sabb.name AS sabb, sabb.type_of_transaction AS tt, sabb.docstatus AS ds,
                      sabb.warehouse AS w, sbe.batch_no AS b, sbe.qty AS q
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-STE-2026-00750' AND sabb.voucher_type='Stock Entry'
               ORDER BY sabb.name, sbe.idx""", as_dict=True):
        print("  ", r)

    print()
    print("== 3) 750 partilerinin ŞU ANKİ durumu ==")
    for b in ["YMM 0012-2026/7", "YMM 0012-2026/9", "2026/8", "YMM 0020-2026/7", "YMM 0020-2026/8", "YMM 0020-2026/9"]:
        d = frappe.db.get_value("Batch", b, ["item", "batch_qty", "manufacturing_date"], as_dict=True)
        if not d:
            print("  ", b, "-> YOK")
            continue
        # SLE bakiye
        sle = frappe.db.sql(
            """SELECT COALESCE(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
               WHERE batch_no=%s AND is_cancelled=0 AND warehouse='Yarı Mamül - FURISAN'""", b)[0][0]
        print("  ", b, "| item:", d["item"], "| batch_qty:", d["batch_qty"], "| SLE net:", sle)

    print()
    print("== 4) YMM 0012/0020 tüketen/üreten sonraki fişler (750'den sonra oluşturulan) ==")
    for kod in ("YMM 0012", "YMM 0020"):
        print("--", kod)
        for r in frappe.db.sql(
                """SELECT se.name AS n, se.docstatus AS ds, se.stock_entry_type AS t, se.work_order AS wo,
                          se.posting_date AS pd, se.creation AS cr, sed.qty AS q, sed.s_warehouse AS s, sed.t_warehouse AS tw
                   FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
                   WHERE sed.item_code=%s AND se.creation > '2026-09-28 13:02:21'
                   ORDER BY se.creation""", kod, as_dict=True):
            print("  ", r)

    print()
    print("== 5) 698 sonrası YMM 0012/0020 partilerini kullanan SABB'ler ==")
    for kod in ("YMM 0012", "YMM 0020"):
        print("--", kod)
        for r in frappe.db.sql(
                """SELECT sabb.voucher_type AS vt, sabb.voucher_no AS vn, sabb.docstatus AS ds,
                          sabb.name AS sabb, sabb.creation AS cr, sbe.batch_no AS b, sbe.qty AS q
                   FROM `tabSerial and Batch Entry` sbe
                   JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
                   WHERE sbe.item_code=%s AND sabb.creation > '2026-09-28 13:02:21'
                   ORDER BY sabb.creation""", kod, as_dict=True):
            print("  ", r)

    print()
    print("== 6) 698 satirlarinin sabb isimleri ==")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00698")
    for it in d.items:
        print("  ", it.idx, it.item_code, it.qty, "sabb:", it.serial_and_batch_bundle, "wh:", it.t_warehouse)
    print("DONE|", frappe.utils.now())