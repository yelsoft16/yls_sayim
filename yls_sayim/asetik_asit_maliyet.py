import frappe


def execute():
    code = 'YRD 0016'
    item = frappe.get_doc('Item', code)
    print('Ürün:', item.item_name)
    print('valuation_method:', item.valuation_method or '-')
    print('standard_rate:', item.standard_rate or 0)
    print('last_purchase_rate:', item.last_purchase_rate or 0)
    print('default_warehouse:', getattr(item, 'default_warehouse', '-') or '-')

    # Item Default tablosu
    item_defaults = frappe.get_all('Item Default', filters={'parent': code}, fields=['company', 'default_warehouse', 'default_price_list', 'default_supplier'])
    print('\nItem Default:')
    for d in item_defaults:
        print('  ', d)

    # En son alınan Purchase Invoice / Receipt fiyatı
    last_pi = frappe.db.sql("""
        SELECT p.name, p.posting_date, p.supplier, c.rate, c.amount, c.qty
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 5
    """, (code,), as_dict=True)
    print('\nSon alış faturaları:')
    for r in last_pi:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"  {r.posting_date} | {r.name} | {sup} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} | {float(r.qty or 0):.2f}")

    last_pr = frappe.db.sql("""
        SELECT p.name, p.posting_date, p.supplier, c.rate, c.amount, c.qty
        FROM `tabPurchase Receipt` p
        INNER JOIN `tabPurchase Receipt Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 5
    """, (code,), as_dict=True)
    print('\nSon alış irsaliyeleri:')
    for r in last_pr:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"  {r.posting_date} | {r.name} | {sup} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} | {float(r.qty or 0):.2f}")
