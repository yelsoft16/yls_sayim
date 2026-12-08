import frappe


def execute():
    # 1) Partiyi bul
    batch = frappe.db.sql(
        """SELECT name, item, batch_qty, reference_doctype, reference_name,
                  qty_to_produce, produced_qty, manufacturing_date, expiry_date
           FROM `tabBatch` WHERE item LIKE 'MMV 0001%%' AND name LIKE '%%183%%'
        """,
        as_dict=True,
    )
    print("BATCH|", batch)

    B = batch[0]["name"] if batch else None
    if not B:
        return

    # 2) Bu partinin üretim girişi (SABB pozitif)
    giris = frappe.db.sql(
        """
        SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sbe.warehouse, sabb.creation
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
        WHERE sbe.batch_no=%s AND sbe.qty > 0
        """,
        B,
        as_dict=True,
    )
    print("PARTI_GIRIS|", giris)

    # 3) İlgili Stock Entry (Manufacture) detayı
    for g in giris:
        if g.vt == "Stock Entry":
            ste = frappe.db.sql(
                """SELECT name, stock_entry_type, purpose, posting_date, docstatus,
                          work_order, total_outgoing_value, total_incoming_value
                   FROM `tabStock Entry` WHERE name=%s""",
                g.vn,
                as_dict=True,
            )
            print("STE|", ste)
            detay = frappe.db.sql(
                """SELECT item_code, s_warehouse, t_warehouse, qty, transfer_qty, basic_rate,
                          is_finished_item, batch_no
                   FROM `tabStock Entry Detail` WHERE parent=%s""",
                g.vn,
                as_dict=True,
            )
            for d in detay:
                print("  SATIR|", d.item_code, "|s=", d.s_warehouse, "|t=", d.t_warehouse,
                      "|q=", d.qty, "|tq=", d.transfer_qty, "|rate=", d.basic_rate,
                      "|fin=", d.is_finished_item, "|batch=", d.batch_no)