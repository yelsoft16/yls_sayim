import frappe


def execute():
    ITEM = "MMA 0001-1"
    BATCH = "MMA 0001-2026/239 S"
    moves = frappe.db.sql(
        """
        SELECT sabb.name bundle, sabb.voucher_type vt, sabb.voucher_no vn,
               sbe.batch_no, sbe.qty, sbe.is_outward, sbe.warehouse,
               sabb.creation
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe
          ON sbe.parent = sabb.name
        WHERE sbe.batch_no = %s
        ORDER BY sabb.creation
        """,
        BATCH,
        as_dict=True,
    )
    print("BATCH|", BATCH, "|TOPLAM|", len(moves))
    for m in moves:
        print(
            "MOVE|",
            m.vt,
            "|",
            m.vn,
            "|qty=",
            m.qty,
            "|dış=",
            m.is_outward,
            "|wh=",
            m.warehouse,
            "|",
            m.creation,
        )