import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            pi.name, pi.posting_date, pi.supplier, pi.supplier_name,
            pi.bill_no, pi.currency, pi.conversion_rate,
            pi.net_total, pi.base_net_total,
            pi.total_taxes_and_charges, pi.base_total_taxes_and_charges,
            pi.grand_total, pi.base_grand_total,
            pi.status, pi.creation
        FROM `tabPurchase Invoice` pi
        WHERE pi.docstatus = 1 AND pi.name = 'ACC-PINV-2026-00533'
        """,
        as_dict=True,
    )
    if not rows:
        print("Fatura bulunamadı")
        return
    pi = rows[0]
    lines = frappe.db.sql(
        """
        SELECT item_code, item_name, qty, stock_qty, uom, stock_uom,
               rate, base_rate, amount, base_net_amount, purchase_receipt
        FROM `tabPurchase Invoice Item`
        WHERE parent = 'ACC-PINV-2026-00533'
        ORDER BY idx
        """,
        as_dict=True,
    )
    print("## FATURA: ACC-PINV-2026-00533")
    print(f"- Fatura tarihi: {pi['posting_date']}")
    print(f"- Tedarikçi: {pi['supplier_name'] or pi['supplier']}")
    print(f"- Tedarikçi fatura no (bill_no): {pi['bill_no'] or '-'}")
    print(f"- Durum: {pi['status']}")
    print(f"- Sistem kayıt zamanı: {pi['creation']}")
    for ln in lines:
        print(f"- SATIR: {ln['item_code']} - {ln['item_name']} | {float(ln['stock_qty'] or ln['qty'] or 0):,.2f} {ln['stock_uom'] or ln['uom']} | birim {float(ln['base_rate'] or 0):,.2f} | KDV hariç {float(ln['base_net_amount'] or 0):,.2f} | irsaliye: {ln['purchase_receipt'] or '-'}")
    print(f"- Fatura net (KDV hariç): {float(pi['base_net_total'] or 0):,.2f} TL")
    print(f"- KDV: {float(pi['base_total_taxes_and_charges'] or 0):,.2f} TL")
    print(f"- KDV dahil genel toplam: {float(pi['base_grand_total'] or 0):,.2f} TL")
    return {"fatura": pi['name'], "tarih": str(pi['posting_date'])}