import frappe


def execute():
    meta = frappe.get_meta("Serial and Batch Bundle")
    prints = []
    for f in meta.fields:
        prints.append((f.fieldname, f.fieldtype, f.options))
    # child table'ları
    ctn = [f.options for f in meta.fields if f.fieldtype == "Table"]
    print("BUNDLE_CHILD_TABLES|", ctn)
    print("FIELDS_SAMPLE|", prints[:40])
    # her child table'ın mevcut tablo adını listele
    for t in ctn:
        try:
            cols = frappe.db.sql(f"SHOW COLUMNS FROM `tab{t}`")
            names = [c[0] for c in cols]
            print("TABLE_OK|", t, "|cols=", names[:20])
        except Exception as e:
            print("TABLE_ERR|", t, "|", e)