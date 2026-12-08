import frappe


def execute():
    print("NOW|", frappe.utils.now())
    old = "YRD 0037-2025/1"
    new = "YRD 0026-2025/1"

    print("OLD_EXISTS|", bool(frappe.db.exists("Batch", old)))
    print("NEW_EXISTS|", bool(frappe.db.exists("Batch", new)))

    d = frappe.db.get_value("Batch", old,
        ["name", "item", "item_name", "batch_id", "batch_qty", "expiry_date", "disabled"], as_dict=True)
    print("BATCH_DOC|", d)

    meta = frappe.get_meta("Batch")
    print("AUTONAME|", meta.autoname, "|allow_rename=", meta.allow_rename)
    fld = meta.get_field("batch_id")
    print("BATCH_ID_FIELD|", fld.fieldtype if fld else None)

    print()
    print("== ESKİ PARTİYE REFERANSLAR ==")
    for dt, col in [("Serial and Batch Entry", "batch_no"), ("Stock Ledger Entry", "batch_no"),
                    ("Stock Entry Detail", "batch_no"), ("Stock Reconciliation Item", "batch_no"),
                    ("Delivery Note Item", "batch_no"), ("Sales Invoice Item", "batch_no"),
                    ("Purchase Receipt Item", "batch_no"), ("Stock Entry", "batch_no")]:
        try:
            f = frappe.get_meta(dt).get_field(col)
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{dt}` WHERE {col}=%s", old)[0][0]
            print(f"REF| {dt}.{col} | ftype={f.fieldtype if f else 'YOK'} | n={n}")
        except Exception as e:
            print(f"REF_ERR| {dt}.{col} |", repr(e)[:80])

    print()
    print("== BATCH LINK ALANLARI (DocField) ==")
    for r in frappe.db.sql(
            """SELECT parent, fieldname FROM `tabDocField`
               WHERE options='Batch' AND fieldtype='Link' ORDER BY parent""", as_dict=True):
        print("  ", r["parent"], "|", r["fieldname"])
    print("== BATCH LINK ALANLARI (Custom Field) ==")
    for r in frappe.db.sql(
            """SELECT dt, fieldname FROM `tabCustom Field`
               WHERE options='Batch' AND fieldtype='Link' ORDER BY dt""", as_dict=True):
        print("  ", r["dt"], "|", r["fieldname"])

    print()
    print("== BUNDLE / SABB ==")
    print("SABB_VIA_SBE|", frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabSerial and Batch Bundle`
           WHERE name IN (SELECT parent FROM `tabSerial and Batch Entry` WHERE batch_no=%s)""", old)[0][0])