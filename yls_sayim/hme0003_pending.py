import frappe


def execute():
    print("NOW|", frappe.utils.now())
    cols = [c[0] for c in frappe.db.sql("SELECT column_name FROM information_schema.columns WHERE table_name='tabBin'")]
    print("BIN_COLS|", cols)
    fields = [f for f in ("warehouse", "actual_qty", "reserved_qty", "ordered_qty", "planned_qty",
                          "indented_qty", "projected_qty", "reserved_qty_for_production",
                          "reserved_qty_for_production_plan", "reserved_qty_for_sub_contract") if f in cols]
    for r in frappe.db.sql(f"SELECT {', '.join(fields)} FROM `tabBin` WHERE item_code='HME 0003'", as_dict=True):
        print("BIN|", dict(r))
    agg = ", ".join([f"SUM({f}) AS {f}" for f in fields if f != "warehouse"])
    print("TOP|", frappe.db.sql(f"SELECT {agg} FROM `tabBin` WHERE item_code='HME 0003'", as_dict=True))
    print("== ACIK IS EMIRLERI (HME 0003 ihtiyaci) ==")
    for r in frappe.db.sql("""SELECT wo.name, wo.status, wo.qty AS wo_qty, woi.required_qty,
        woi.transferred_qty, (woi.required_qty - woi.transferred_qty) AS kalan
        FROM `tabWork Order Item` woi JOIN `tabWork Order` wo ON wo.name=woi.parent
        WHERE woi.item_code='HME 0003' AND wo.docstatus=1 AND wo.status NOT IN ('Closed','Completed','Stopped','Cancelled')
        ORDER BY wo.creation DESC""", as_dict=True):
        print("WO|", dict(r))
    print("== STOK REZERVASYON KAYITLARI ==")
    try:
        for r in frappe.db.sql("""SELECT name, voucher_type, voucher_no, reserved_qty, delivered_qty, status
            FROM `tabStock Reservation Entry` WHERE item_code='HME 0003'
            AND status NOT IN ('Closed','Cancelled','Delivered') ORDER BY creation DESC LIMIT 20""", as_dict=True):
            print("SRE|", dict(r))
    except Exception as e:
        print("SRE_ERR|", repr(e)[:200])
    print("DONE|", frappe.utils.now())