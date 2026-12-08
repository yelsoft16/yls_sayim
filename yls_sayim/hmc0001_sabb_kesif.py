import frappe


def execute():
    # PINV 00131 ile oluşan SABB var mı, batch_no ne?
    sab = frappe.db.sql(
        """SELECT sabb.name bundle, sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse,
                  sbe.item_code, sbe.is_outward, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_no='ACC-PINV-2026-00131' OR sabb.voucher_no='MAT-PRE-2026-00007'
           ORDER BY sabb.creation""",
        as_dict=True,
    )
    print("SABB_IPUCU|", sab)

    # HMÇ 0001 için batch_atamalı her SABB (giriş+çıkış)
    tum = frappe.db.sql(
        """SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse,
                  sbe.is_outward, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='HMÇ 0001'
           ORDER BY sabb.creation""",
        as_dict=True,
    )
    print("SABB_TUM|", len(tum))
    for t in tum:
        print("  |", t.vt, "|", t.vn, "|batch=", t.batch_no, "|q=", t.qty, "|wh=", t.warehouse, "|dış=", t.is_outward)

    # SLE'de batch_no dolu olan HMÇ 0001 satırları (v16'da bazen dolu olur)
    sle = frappe.db.sql(
        """SELECT voucher_no, batch_no, actual_qty, warehouse FROM `tabStock Ledger Entry`
           WHERE item_code='HMÇ 0001' AND batch_no IS NOT NULL AND batch_no != ''""",
        as_dict=True,
    )
    print("SLE_BATCH_DOLU|", sle)