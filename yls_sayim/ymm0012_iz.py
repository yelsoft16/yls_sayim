import frappe


def execute():
    print("== 1) TAM TRACEBACK'LER ==")
    times = ["2026-09-28 12:16:07.663711", "2026-09-28 12:16:07.854670", "2026-09-28 12:16:07.862846",
             "2026-09-28 12:00:10.857485", "2026-09-28 11:32:03.294352"]
    for ts in times:
        rows = frappe.db.sql("SELECT name, error FROM `tabError Log` WHERE creation=%s", ts, as_dict=True)
        for r in rows:
            print("=====", ts)
            print((r["error"] or "")[:3500])
            print()

    print("== 2) SABB-00005985 ==")
    print(frappe.db.sql(
        """SELECT name, voucher_type, voucher_no, docstatus, item_code, warehouse, total_qty,
                  creation, owner, naming_series
           FROM `tabSerial and Batch Bundle` WHERE name='SABB-00005985'""", as_dict=True))
    print(frappe.db.sql(
        """SELECT name, batch_no, serial_no, qty, warehouse, is_cancelled, item_code
           FROM `tabSerial and Batch Entry` WHERE parent='SABB-00005985' ORDER BY idx""", as_dict=True))

    print("== 3) TASLAK STE-00694 ==")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00694")
    print("HDR| purpose=", d.purpose, "| type=", d.stock_entry_type, "| ds=", d.docstatus,
          "| wo=", d.get("work_order"), "| from_bom=", d.get("from_bom"))
    for r in d.items:
        print("ROW|", r.item_code, "|", r.qty, r.uom, "| s=", r.s_warehouse, "| t=", r.t_warehouse,
              "| bf=", r.get("use_serial_batch_fields"), "| sab=", r.get("serial_and_batch_bundle"),
              "| bno=", r.get("batch_no"), "| fin=", r.get("is_finished_item"), "| tq=", r.get("transfer_qty"))

    print("== 4) YMM 0012 SABB GECMISI ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sbe.batch_no, sbe.qty, sbe.warehouse, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code='YMM 0012' ORDER BY sabb.creation DESC LIMIT 30""", as_dict=True):
        print("  ", r)

    print("== 5) MANUFACTURING SETTINGS ==")
    ms = frappe.get_single("Manufacturing Settings")
    for df in ms.meta.fields:
        if any(k in (df.fieldname or "").lower() for k in ["batch", "serial", "work_order", "wo_"]):
            try:
                print("MS|", df.fieldname, "=", ms.get(df.fieldname))
            except Exception:
                pass

    print("== 6) STOCK SETTINGS ==")
    ss = frappe.get_single("Stock Settings")
    for f in ["enable_serial_and_batch_no_for_item", "use_serial_batch_fields",
              "auto_create_serial_and_batch_bundle_for_outward",
              "set_serial_and_batch_bundle_naming_based_on_naming_series",
              "allow_negative_stock_for_batch", "disable_serial_no_and_batch_selector",
              "pick_serial_and_batch_based_on", "do_not_use_batchwise_valuation",
              "auto_reserve_serial_and_batch"]:
        print("SS|", f, "=", ss.get(f))

    print("== 7) TUM '2026/x' ISIMLI BATCHLER ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE name LIKE '2026/%' ORDER BY name""", as_dict=True):
        print("  ", r)