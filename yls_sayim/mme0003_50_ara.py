import frappe


def execute():
    ITEM = "MME 0003"
    # 50 adetlik irsaliye satırları (her durumda)
    rows = frappe.db.sql(
        """SELECT dni.parent dn, dni.qty, dn.posting_date, dn.customer_name, dn.docstatus,
                  dn.is_return, dn.amended_from
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND ABS(dni.qty)=50
           ORDER BY dn.posting_date""",
        ITEM,
        as_dict=True,
    )
    print("DN_50|", len(rows))
    for r in rows:
        print("  |", r.dn, "|", r.posting_date, "|q=", r.qty, "|", (r.customer_name or "")[:45],
              "|ds=", r.docstatus, "|iade=", r.is_return, "|amend=", r.amended_from)
        # parti dağılımı
        b = frappe.db.sql(
            """SELECT sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no=%s AND sbe.item_code=%s""",
            (r.dn, ITEM),
            as_dict=True,
        )
        for x in b:
            print("      PARTI|", x.batch_no, "|", x.qty)

    # 208-3 partisinin hareketleri (stokta 50 kalan parti)
    B = "MME 0003-2026/208-3"
    mv = frappe.db.sql(
        """SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no=%s ORDER BY sabb.creation""",
        B,
        as_dict=True,
    )
    print("PARTI_208_3|", mv)