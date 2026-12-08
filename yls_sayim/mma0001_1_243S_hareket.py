import frappe


def execute():
    ITEM = "MMA 0001-1"
    adaylar = frappe.db.sql(
        "SELECT name, item, batch_qty FROM `tabBatch` WHERE item=%s AND name LIKE '%%243%%'",
        ITEM,
        as_dict=True,
    )
    print("ADAY|", adaylar)
    if not adaylar:
        return
    B = adaylar[0]["name"]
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
    print("PARTİ|", B, "|hareket:", len(rows))
    for r in rows:
        print("MOVE|", r.vt, "|", r.vn, "|qty=", r.qty, "|dış=", r.is_outward, "|", r.creation)