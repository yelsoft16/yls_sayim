import frappe

SE = "MAT-STE-2026-00975"


def execute():
    print("NOW|", frappe.utils.now())
    h = frappe.db.get_value("Stock Entry", SE, ["stock_entry_type", "purpose", "docstatus",
        "posting_date", "posting_time", "work_order", "company", "from_warehouse",
        "to_warehouse", "remarks", "amended_from"], as_dict=True)
    print("SE|", dict(h))
    for d in frappe.db.sql("""SELECT idx, item_code, qty, uom, s_warehouse, t_warehouse,
        basic_rate, valuation_rate, serial_and_batch_bundle, use_serial_batch_fields, is_finished_item
        FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""", SE, as_dict=True):
        print("SATIR|", dict(d))
        if d["serial_and_batch_bundle"]:
            for b in frappe.db.sql("""SELECT batch_no, qty, is_outward FROM `tabSerial and Batch Entry`
                WHERE parent=%s""", d["serial_and_batch_bundle"], as_dict=True):
                print("   BUNDLE|", dict(b))
    print("SLE_SAYI|", frappe.db.sql("""SELECT COUNT(*) n, SUM(actual_qty) q, SUM(stock_value_difference) svd
        FROM `tabStock Ledger Entry` WHERE voucher_no=%s AND is_cancelled=0""", SE, as_dict=True))
    cols = [c[0] for c in frappe.db.sql("""SELECT column_name FROM information_schema.columns
        WHERE table_name='tabStock Entry Detail'""")]
    print("NO_COPY_KONTROL| serial_and_batch_bundle kolonu var:", "serial_and_batch_bundle" in cols)
    import json
    js = json.load(open("/home/frappe/frappe-bench/apps/erpnext/erpnext/stock/doctype/stock_entry_detail/stock_entry_detail.json"))
    for f in js["fields"]:
        if f.get("fieldname") in ("serial_and_batch_bundle", "use_serial_batch_fields", "batch_no"):
            print("JSON|", f.get("fieldname"), "| no_copy:", f.get("no_copy"), "| allow_on_submit:",
                  f.get("allow_on_submit"))
    print("SONRAKI_HAREKET|", frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse,
        actual_qty, qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code='MMP 0002'
        AND is_cancelled=0 AND posting_date >= '2026-11-14' ORDER BY posting_date, creation""", as_dict=True))