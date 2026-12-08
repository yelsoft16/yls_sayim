import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT name, posting_date, creation, supplier_name, bill_no, docstatus,
               base_net_total, base_total_taxes_and_charges, base_grand_total, status
        FROM `tabPurchase Invoice`
        WHERE name IN ('ACC-PINV-2026-00619', 'ACC-PINV-2026-00620')
        """,
        as_dict=True,
    )
    for r in rows:
        print(f"FATURA {r['name']} | tarih={r['posting_date']} | creation={r['creation']} | durum={r['status']} | bill_no={r['bill_no']}")
        lines = frappe.db.sql(
            """
            SELECT item_code, item_name, stock_qty, stock_uom, base_rate, base_net_amount
            FROM `tabPurchase Invoice Item` WHERE parent = %s ORDER BY idx
            """,
            r["name"],
            as_dict=True,
        )
        for ln in lines:
            print(f"   SATIR: {ln['item_code']} - {ln['item_name']} | {float(ln['stock_qty'] or 0):,.2f} {ln['stock_uom']} | birim={float(ln['base_rate'] or 0):,.2f} | KDV hariç={float(ln['base_net_amount'] or 0):,.2f}")
        print(f"   NET={float(r['base_net_total'] or 0):,.2f} | KDV={float(r['base_total_taxes_and_charges'] or 0):,.2f} | DAHIL={float(r['base_grand_total'] or 0):,.2f}")