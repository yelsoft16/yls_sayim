import frappe


def execute():
    B = "MMA 0001-1 -2026/243 S"
    # Bu partiden yapılan TÜM çıkışlar (DN + STE)
    rows = frappe.db.sql(
        """
        SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sabb.creation
        FROM `tabSerial and Batch Bundle` sabb
        JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
        WHERE sbe.batch_no=%s AND sbe.qty < 0
        ORDER BY sabb.creation
        """,
        B,
        as_dict=True,
    )
    print("PARTIDEN_CIKIS|")
    for r in rows:
        print("  |", r.vt, "|", r.vn, "|q=", r.qty, "|", r.creation)

    # DN 00447 ailesi (amend var mı?)
    aile = frappe.db.sql(
        """SELECT name, customer_name, posting_date, docstatus, amended_from, is_return
           FROM `tabDelivery Note`
           WHERE name LIKE 'MAT-DN-2026-00447%%' OR amended_from='MAT-DN-2026-00447'
        """,
        as_dict=True,
    )
    print("DN_00447_AILESI|", aile)

    # EFES GIDA'ya MMA 0001-1 için tüm sevkler
    efes = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dni.qty, dn.docstatus, dn.amended_from
        FROM `tabDelivery Note` dn
        JOIN `tabDelivery Note Item` dni ON dni.parent = dn.name
        WHERE dn.customer_name LIKE 'EFES%%' AND dni.item_code='MMA 0001-1'
        ORDER BY dn.posting_date
        """,
        as_dict=True,
    )
    print("EFES_SEVK|", efes)

    # Aynı gün (02.09) MMA 0001-1 288'lik tüm onaylı DN'ler
    ayni = frappe.db.sql(
        """
        SELECT dn.name, dn.customer_name, dni.qty, dn.docstatus, dn.amended_from
        FROM `tabDelivery Note` dn
        JOIN `tabDelivery Note Item` dni ON dni.parent = dn.name
        WHERE dn.posting_date='2026-09-02' AND dni.item_code='MMA 0001-1' AND dn.docstatus=1
        ORDER BY dn.name
        """,
        as_dict=True,
    )
    print("02_09_MMA_DN|", ayni)