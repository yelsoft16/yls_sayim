import frappe


def execute():
    print("BIN_NOW|", frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value FROM `tabBin` WHERE item_code='MME 0003' AND actual_qty!=0",
        as_dict=True))
    print("BATCH_NOW|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='MME 0003' AND batch_qty!=0 ORDER BY name",
        as_dict=True))

    # STE 00593 detay
    d = frappe.db.sql(
        """SELECT sed.item_code, sed.qty, sed.t_warehouse, sed.batch_no, sed.serial_and_batch_bundle,
                  ste.stock_entry_type, ste.posting_date, ste.docstatus, ste.owner, ste.creation
           FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` ste ON ste.name=sed.parent
           WHERE sed.parent='MAT-STE-2026-00593'""",
        as_dict=True,
    )
    print("STE_593|", d)

    # SERDAR 50 (DN 00367) ve batch 208-5'e giden tüm 50'lik çıkışlar + iade var mı
    iade = frappe.db.sql(
        """SELECT name, customer_name, posting_date, is_return, return_against, docstatus
           FROM `tabDelivery Note`
           WHERE customer_name LIKE 'SERDAR GIDA%' AND is_return=1""",
        as_dict=True,
    )
    print("SERDAR_IADE|", iade)

    # 50'lik sevklerin fatura durumu
    for dn in ["MAT-DN-2026-00030", "MAT-DN-2026-00049", "MAT-DN-2026-00058", "MAT-DN-2026-00140",
               "MAT-DN-2026-00150", "MAT-DN-2026-00158", "MAT-DN-2026-00195", "MAT-DN-2026-00250",
               "MAT-DN-2026-00367"]:
        si = frappe.db.sql(
            """SELECT parent, qty, docstatus FROM `tabSales Invoice Item`
               WHERE item_code='MME 0003' AND delivery_note=%s""",
            dn,
            as_dict=True,
        )
        print("FATURA|", dn, "|", si)