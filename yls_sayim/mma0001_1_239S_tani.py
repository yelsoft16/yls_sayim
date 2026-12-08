import frappe


def execute():
    ITEM = "MMA 0001-1"
    BATCH = "MMA 0001-2026/239 S"
    b = frappe.db.sql(
        "SELECT name, item, batch_qty FROM `tabBatch` WHERE name=%s", BATCH, as_dict=True
    )
    if not b:
        yak = frappe.db.sql(
            "SELECT name, item, batch_qty FROM `tabBatch` WHERE item=%s AND name LIKE '%%239%%'",
            ITEM,
            as_dict=True,
        )
        print("BATCH_YOK|", BATCH)
        print("YAKIN|", yak)
        return
    print("BATCH|", b)
    moves = frappe.db.sql(
        """
        SELECT sabb.voucher_type, sabb.voucher_no, sabb.qty, sabb.is_cancelled
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Bundle Batch` sbbb
          ON sbbb.parent = sabb.name
        WHERE sbbb.batch_no = %s
        """,
        BATCH,
        as_dict=True,
    )
    print("TOPLAM_HAREKET|", len(moves))
    for m in moves:
        print("MOVE|", m.voucher_type, "|", m.voucher_no, "|qty=", m.qty, "|canc=", m.is_cancelled)