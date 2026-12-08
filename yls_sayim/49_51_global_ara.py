import frappe
from datetime import date, timedelta


def execute():
    bugun = date.today()
    bas = bugun - timedelta(days=75)

    # Son 75 günde qty=51 olan irsaliye satırları (tüm ürünler)
    dn51 = frappe.db.sql(
        """
        SELECT dni.parent dn, dni.item_code, dni.qty, dn.posting_date, dn.customer_name,
               dn.docstatus, dn.is_return
        FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.qty=51 AND dn.docstatus=1 AND dn.posting_date>=%s
        """,
        bas,
        as_dict=True,
    )
    print("DN_QTY51|", len(dn51))
    for r in dn51:
        print("  |", r.dn, "|", r.item_code, "|q=", r.qty, "|", r.posting_date, "|", (r.customer_name or "")[:35], "|ret=", r.is_return)

    si49 = frappe.db.sql(
        """
        SELECT sii.parent si, sii.item_code, sii.qty, sii.dn_detail, sii.delivery_note,
               si.posting_date, si.customer_name, si.docstatus, si.is_return
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.qty=49 AND si.docstatus=1 AND si.posting_date>=%s
        """,
        bas,
        as_dict=True,
    )
    print("SI_QTY49|", len(si49))
    for r in si49:
        print("  |", r.si, "|", r.item_code, "|q=", r.qty, "|", r.posting_date, "|", (r.customer_name or "")[:35], "|dn=", r.delivery_note, "|ret=", r.is_return)