import frappe


def execute():
    # PINV 00131 detayı
    pi = frappe.db.sql(
        """SELECT name, supplier, posting_date, docstatus, is_return, total_qty, grand_total
           FROM `tabPurchase Invoice` WHERE name='ACC-PINV-2026-00131'""",
        as_dict=True,
    )
    print("PINV|", pi)
    satir = frappe.db.sql(
        """SELECT item_code, qty, received_qty, rate, amount, warehouse, batch_no, purchase_receipt
           FROM `tabPurchase Invoice Item` WHERE parent='ACC-PINV-2026-00131'""",
        as_dict=True,
    )
    print("PINV_SATIR|", satir)

    # PRE 00007 detay
    pre = frappe.db.sql(
        """SELECT sed.item_code, sed.qty, sed.warehouse, sed.batch_no
           FROM `tabPurchase Receipt Item` sed
           WHERE sed.parent='MAT-PRE-2026-00007'""",
        as_dict=True,
    )
    print("PRE_00007|", pre)

    # 90 kg'ın SABB parti ataması (PINV kaynaklı +90)
    sab = frappe.db.sql(
        """SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code='HMÇ 0001' AND sbe.qty>0
           ORDER BY sabb.creation""",
        as_dict=True,
    )
    print("SABB_GIRIS|", sab)

    # 90 kg'a karşılık gelen diğer referanslar
    for ref in ["ACC-PINV-2026-00131", "MAT-PRE-2026-00007"]:
        r = frappe.db.sql(
            """SELECT voucher_type, voucher_no, actual_qty, posting_date, warehouse, batch_no
               FROM `tabStock Ledger Entry`
               WHERE item_code='HMÇ 0001' AND voucher_no=%s""",
            ref,
            as_dict=True,
        )
        print("SLE_REF|", ref, "|", r)