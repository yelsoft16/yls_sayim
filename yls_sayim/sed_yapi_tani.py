import frappe


def execute():
    # Settings tekton (Singleton) — frappe.get_single ile oku
    try:
        s = frappe.get_single("Stock Entry Settings")
        print("SE_SETTINGS|", s.as_dict())
    except Exception as e:
        print("SE_SETTINGS_HATA|", e)
    # STE 00513 çıktı satırının tüm alanları
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabStock Entry Detail`")
    colnames = [c[0] for c in cols]
    print("SED_KOLONLAR|", [c for c in colnames if "batch" in c or "serial" in c or "bundle" in c])
    det = frappe.db.sql(
        """SELECT item_code, qty, transfer_qty, batch_no, serial_and_batch_bundle,
                  s_warehouse, t_warehouse, use_serial_batch_fields
           FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00513'
             AND item_code='MMA 0001-1'""",
        as_dict=True,
    )
    print("STE_00513_SATIR|", det)