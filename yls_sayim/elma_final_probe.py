import frappe

V = ["MAT-STE-2026-00092", "MAT-STE-2026-00101", "MAT-STE-2026-00104", "MAT-STE-2026-00105",
     "MAT-STE-2026-00109", "MAT-STE-2026-00110", "MAT-STE-2026-00115",
     "MAT-STE-2026-00503", "MAT-STE-2026-00504", "MAT-STE-2026-00505",
     "MAT-STE-2026-00508", "MAT-STE-2026-00509", "MAT-STE-2026-00510"]


def execute():
    print("NOW|", frappe.utils.now())
    for v in V:
        hdr = frappe.db.get_value("Stock Entry", v, ["docstatus", "stock_entry_type", "work_order", "posting_date"], as_dict=True)
        print()
        print(f"## {v} | {hdr.stock_entry_type} | {hdr.posting_date} | WO={hdr.work_order} | ds={hdr.docstatus}")
        for d in frappe.db.sql(
                """SELECT idx, item_code, qty, s_warehouse, t_warehouse, serial_and_batch_bundle b
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", v, as_dict=True):
            mark = ""
            if d.item_code in ("MME 0001", "MME 0003"):
                if d.b:
                    sbe = frappe.db.sql(
                        "SELECT batch_no, qty, is_outward FROM `tabSerial and Batch Entry` WHERE parent=%s",
                        d.b, as_dict=True)
                    bstr = " | ".join(f"{x.batch_no}:{x.qty}" for x in sbe) or "(SBE YOK)"
                    sabb_ds = frappe.db.get_value("Serial and Batch Bundle", d.b, ["docstatus", "is_cancelled"], as_dict=True)
                    mark = f" <<MME>> bundle={d.b} [{sabb_ds.docstatus}{'/c' if sabb_ds.is_cancelled else ''}] {bstr}"
                else:
                    mark = " <<MME>> BUNDLE YOK!"
                n_sle = frappe.db.sql(
                    """SELECT COUNT(*), IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
                       WHERE voucher_no=%s AND voucher_type='Stock Entry' AND voucher_detail_no=%s""",
                    (v, d.name))[0]
                mark += f" | SLE={n_sle[0]} q={n_sle[1]}"
            print(f"  R{d.idx}| {d.item_code} | q={d.qty} | {d.s_warehouse} -> {d.t_warehouse}{mark}")

    print()
    print("== 'Material Consumption for Manufacture' negatifleri (tum MME partileri) ==")
    rows = frappe.db.sql("""
        SELECT sbe.batch_no, sabb.voucher_no, se.posting_date, SUM(sbe.qty) q
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        JOIN `tabStock Entry` se ON se.name=sabb.voucher_no
        WHERE sbe.item_code IN ('MME 0001','MME 0003') AND sabb.docstatus=1 AND sabb.is_cancelled=0
          AND sbe.is_cancelled=0 AND sbe.qty<0 AND se.docstatus=1
          AND se.stock_entry_type='Material Consumption for Manufacture'
        GROUP BY sbe.batch_no, sabb.voucher_no""", as_dict=True)
    print("MCM_NEG|", rows or "(yok)")

    print()
    print("== Bin vs parti toplam (MME 0001 + MME 0003) ==")
    for c in ("MME 0001", "MME 0003"):
        bt = frappe.db.sql("SELECT IFNULL(SUM(batch_qty),0) FROM `tabBatch` WHERE item=%s", c)[0][0]
        bn = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", c)[0][0]
        print(f"RECON| {c} | parti={float(bt):g} | bin={float(bn):g} | {'OK' if abs(float(bt)-float(bn))<0.011 else 'FARK!'}")
    print("DONE|", frappe.utils.now())