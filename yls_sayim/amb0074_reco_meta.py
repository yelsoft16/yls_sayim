import frappe


def execute():
    meta = frappe.get_meta("Stock Reconciliation Item")
    alanlar = [f.fieldname for f in meta.fields]
    print("RECO_ITEM_ALANLAR|", [a for a in alanlar if "batch" in a or "serial" in a or "bundle" in a or "warehouse" in a or "qty" in a])
    # Mevcut reco 00007 satır yapısı (620'nin girdiği fiş)
    r = frappe.db.sql(
        """SELECT item_code, warehouse, qty, batch_no, serial_and_batch_bundle, use_serial_batch_fields, valuation_rate
           FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00007'""",
        as_dict=True,
    )
    print("RECO_00007_SATIR|", r)