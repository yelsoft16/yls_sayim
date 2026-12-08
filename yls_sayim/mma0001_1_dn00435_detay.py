import frappe


def execute():
    dns = frappe.db.sql(
        """SELECT name, customer_name, posting_date, docstatus, is_return
           FROM `tabDelivery Note`
           WHERE name LIKE 'MAT-DN-2026-00435%%'
           ORDER BY name""",
        as_dict=True,
    )
    print("DN_00435_AILESI|", dns)
    # bu DN'nin MMA 0001-1 satırı toplamı ve parti dağılımı (bundle)
    rows = frappe.db.sql(
        """SELECT sabb.voucher_no vn, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_no LIKE 'MAT-DN-2026-00435%%' AND sbe.item_code='MMA 0001-1'
        """,
        as_dict=True,
    )
    print("DN_00435_MMA_BUNDLE|", rows)