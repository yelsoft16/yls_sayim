import frappe
from datetime import date, timedelta


def execute():
    bugun = date.today()
    bas = bugun - timedelta(days=45)

    dn = frappe.db.sql(
        """
        SELECT dni.parent dn, dni.item_code, dni.qty, dn.posting_date, dn.customer_name,
               dn.docstatus, dn.is_return
        FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.qty IN (49,51) AND dn.posting_date>=%s AND dn.docstatus IN (0,2)
        """,
        bas,
        as_dict=True,
    )
    print("DN_TASLAK_49_51|", dn)

    si = frappe.db.sql(
        """
        SELECT sii.parent si, sii.item_code, sii.qty, si.posting_date, si.customer_name,
               si.docstatus, si.is_return
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.qty IN (49,51) AND si.posting_date>=%s AND si.docstatus IN (0,2)
        """,
        bas,
        as_dict=True,
    )
    print("SI_TASLAK_49_51|", si)

    # Satış emri tarafı: SO satırı 51, teslim edilen 49? siparişlerde arayalım
    so = frappe.db.sql(
        """
        SELECT soi.parent so, soi.item_code, soi.qty, so.transaction_date, so.customer_name,
               so.docstatus, soi.delivered_qty, soi.stock_qty
        FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.qty IN (49,51) AND so.transaction_date>=%s
        """,
        bas,
        as_dict=True,
    )
    print("SO_49_51|", len(so))
    for r in so:
        print("  |", r.so, "|", r.item_code, "|q=", r.qty, "|", r.transaction_date, "|", (r.customer_name or "")[:35], "|ds=", r.docstatus, "|deliv=", r.delivered_qty)