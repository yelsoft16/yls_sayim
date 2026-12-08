import frappe


def execute():
    ITEM = "MME 0003"
    # Aynı evrakta mükerrer SLE satırı (çift düşüm izi)
    r = frappe.db.sql(
        """SELECT voucher_type vt, voucher_no vn, COUNT(*) c, SUM(actual_qty) tot,
                  MIN(actual_qty) mn, MAX(actual_qty) mx
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0
           GROUP BY voucher_type, voucher_no
           HAVING c > 1
           ORDER BY vn""",
        ITEM,
        as_dict=True,
    )
    print("COKLU_SLE|", len(r))
    for x in r:
        satirlar = frappe.db.sql(
            """SELECT actual_qty, posting_date, warehouse FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND voucher_no=%s AND is_cancelled=0""",
            (ITEM, x.vn),
            as_dict=True,
        )
        print("  |", x.vt, "|", x.vn, "|adet=", x.c, "|toplam=", x.tot, "|", [(s.actual_qty, str(s.posting_date)) for s in satirlar])

    # Çıkış evraklarında parti ataması qty ile uyumsuz mu (eksik/fazla)
    print("--- DN PARTİ UYUM ---")
    dn = frappe.db.sql(
        """SELECT dni.parent dn, dni.qty FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND dn.docstatus=1""",
        ITEM,
        as_dict=True,
    )
    for d in dn:
        sab = frappe.db.sql(
            """SELECT IFNULL(SUM(sbe.qty),0) q FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no=%s AND sbe.item_code=%s""",
            (d.dn, ITEM),
        )[0][0]
        if abs((sab or 0) + (d.qty or 0)) > 0.001:
            print("  UYUMSUZ|", d.dn, "|DN=", d.qty, "|parti=", sab)