import frappe


def execute():
    for B in ["MMA 0001-2026/238 S", "MMA 0001-2026/239 S", "MMA 0001-1-2026/240 S", "MMA 0001-1 -2026/243 S"]:
        r = frappe.db.sql(
            "SELECT name, batch_qty FROM `tabBatch` WHERE name=%s", B, as_dict=True
        )
        print("BATCH|", B, "|", r)
    dn = frappe.db.sql(
        "SELECT name, customer_name, posting_date, docstatus FROM `tabDelivery Note` WHERE name='MAT-DN-2026-00435'",
        as_dict=True,
    )
    print("DN|", dn)
    rows = frappe.db.sql(
        """SELECT item_code, qty, docstatus FROM `tabDelivery Note Item`
           WHERE parent='MAT-DN-2026-00435' AND item_code='MMA 0001-1'""",
        as_dict=True,
    )
    print("DN_MMA_SATIR|", rows)
    # SLE kayıtları (onaylı fişin gerçek muhasebesi) bu DN için
    sle = frappe.db.sql(
        """SELECT sle.voucher_no, sle.item_code, sle.actual_qty, sle.warehouse
           FROM `tabStock Ledger Entry` sle
           WHERE sle.voucher_no='MAT-DN-2026-00435' AND sle.item_code='MMA 0001-1'
           ORDER BY sle.creation""",
        as_dict=True,
    )
    print("SLE_DN|", sle)