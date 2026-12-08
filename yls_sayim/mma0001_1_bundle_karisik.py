import frappe


def execute():
    # DN 00432-1'in MMA 0001-1 için tüm parti çekilişleri
    rows = frappe.db.sql(
        """SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty, sbe.is_outward, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_no='MAT-DN-2026-00432-1' AND sbe.item_code='MMA 0001-1'
        """,
        as_dict=True,
    )
    print("DN0432_1_MMA|", rows)

    # 238 S ve 239 S tüm bağlı bundle
    for B in ["MMA 0001-2026/238 S", "MMA 0001-2026/239 S"]:
        rows = frappe.db.sql(
            """SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.batch_no, sbe.qty,
                      sbe.is_outward, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no=%s
               ORDER BY sabb.creation
            """,
            B,
            as_dict=True,
        )
        print("== PARTİ", B, "==")
        for r in rows:
            print("   ", r.vt, "|", r.vn, "|qty=", r.qty, "|dış=", r.is_outward, "|", r.creation)