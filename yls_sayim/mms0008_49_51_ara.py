import frappe


def execute():
    ITEM = "MMŞ 0008"
    si49 = frappe.db.sql(
        """
        SELECT sii.parent si, sii.qty, sii.dn_detail, sii.delivery_note, si.posting_date,
               si.customer_name, si.docstatus, si.is_return, sii.sales_order
        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.item_code=%s AND sii.qty IN (51, 49)
        """,
        ITEM,
        as_dict=True,
    )
    print("SI_51_49|", si49)

    bos = frappe.db.sql(
        """
        SELECT sii.parent si, sii.qty, sii.delivery_note, si.posting_date, si.customer_name
        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.item_code=%s AND si.docstatus=1 AND (sii.dn_detail IS NULL OR sii.dn_detail='')
        """,
        ITEM,
        as_dict=True,
    )
    print("SI_DN_BAGLANTISIZ|", len(bos))
    for b in bos:
        print("   |", b.si, "|q=", b.qty, "|dn=", b.delivery_note, "|", b.posting_date, "|", (b.customer_name or "")[:30])