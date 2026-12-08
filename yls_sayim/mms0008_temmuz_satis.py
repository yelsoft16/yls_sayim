import frappe


def execute():
    ITEM = "MMŞ 0008"
    rows = frappe.db.sql(
        """
        SELECT dni.parent dn, dni.qty, dni.uom, dn.posting_date, dn.customer, dn.customer_name
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE dni.item_code = %s
          AND dn.docstatus = 1
          AND dn.is_return = 0
          AND dn.posting_date >= '2026-07-01'
          AND dn.posting_date <= '2026-07-31'
        ORDER BY dn.posting_date, dn.name
        """,
        ITEM,
        as_dict=True,
    )
    toplam = 0.0
    print("DN_SATIR|", len(rows))
    for r in rows:
        toplam += r.qty
        print("DN|", r.dn, "|", r.posting_date, "|q=", r.qty, "|", (r.customer_name or "")[:40])
    print("TOPLAM|", toplam)