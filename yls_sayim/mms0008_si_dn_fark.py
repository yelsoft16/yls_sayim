import frappe


def execute():
    ITEM = "MMŞ 0008"
    # Satış faturaları (onaylı) ve bağlı irsaliye satırları — qty karşılaştır
    rows = frappe.db.sql(
        """
        SELECT sii.parent si, sii.qty si_qty, sii.dn_detail, sii.delivery_note,
               sii.rate, sii.amount, si.customer_name, si.posting_date si_date,
               si.is_return, si.return_against, si.docstatus si_ds,
               dni.qty dn_qty, dni.parent dn
        FROM `tabSales Invoice Item` sii
        LEFT JOIN `tabDelivery Note Item` dni ON dni.name = sii.dn_detail
        LEFT JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE sii.item_code = %s
          AND si.docstatus = 1
        ORDER BY si.posting_date DESC, si.name
        """,
        ITEM,
        as_dict=True,
    )
    print("SI_SATIR|", len(rows))
    for r in rows:
        fark = ""
        if r.dn_detail and r.dn_qty is not None and abs((r.si_qty or 0) - (r.dn_qty or 0)) > 1e-9:
            fark = " <-- FARK"
        print(
            "SI|", r.si, "|", r.si_date, "|q=", r.si_qty, "|iade=", r.is_return,
            "|DN=", r.dn, "|dn_q=", r.dn_qty, "|müşteri=", (r.customer_name or "")[:30],
            "|tutar=", r.amount, fark,
        )