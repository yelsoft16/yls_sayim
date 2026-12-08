import frappe


def execute():
    # STE 00410 başlık/yaratıcı/açıklama
    h = frappe.db.sql(
        """SELECT name, owner, creation, modified_by, remarks, posting_date,
                  stock_entry_type, purpose, docstatus, work_order, company
           FROM `tabStock Entry` WHERE name='MAT-STE-2026-00410'""",
        as_dict=True,
    )
    print("STE_00410|", h)

    # batch 183 AD tüm hareketler (SABB)
    B = "MMV 0001-2026/183 AD"
    rows = frappe.db.sql(
        """
        SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sbe.is_outward, sabb.creation
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
        WHERE sbe.batch_no=%s
        ORDER BY sabb.creation
        """,
        B,
        as_dict=True,
    )
    print("PARTI_183AD_HAREKET|", len(rows))
    for r in rows:
        print("MOVE|", r.vt, "|", r.vn, "|q=", r.qty, "|dış=", r.is_outward, "|", r.creation)

    # SLE kontrol: bu parti SLE'de batch_satırı taşır mı
    sle = frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, posting_date, batch_no, is_cancelled
           FROM `tabStock Ledger Entry` WHERE item_code='MMV 0001-1' AND batch_no=%s
           ORDER BY posting_date, creation""",
        B,
        as_dict=True,
    )
    print("SLE_BATCH|", sle)