import frappe


def latest_row_for_item(code):
    # first purchase invoice, then receipt
    pi = frappe.db.sql("""
        SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 1
    """, (code,), as_dict=True)
    if pi:
        r = pi[0]
        return 'Fatura', r
    pr = frappe.db.sql("""
        SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.qty, c.rate, c.amount
        FROM `tabPurchase Receipt` p
        INNER JOIN `tabPurchase Receipt Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 1
    """, (code,), as_dict=True)
    if pr:
        r = pr[0]
        return 'İrsaliye', r
    return None, None


def execute():
    items = frappe.db.sql("""
        SELECT name, item_name
        FROM tabItem
        WHERE LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(name) LIKE %s
        ORDER BY name
    """, ('%a/9%', '%a9%', '%a/9%'), as_dict=True)

    print('| Ürün Kodu | Ürün Adı | Evrak Türü | Evrak No | Tarih | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---|---:|---:|---:|')
    for it in items:
        tur, r = latest_row_for_item(it.name)
        if not r:
            print(f'| {it.name} | {it.item_name} | - | - | - | - | - | - | - |')
            continue
        supplier = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {it.name} | {it.item_name} | {tur} | {r.evrak_no} | {r.posting_date} | {supplier} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")

    # ayrıca en yüksek tarihli A/9 teneke kutu kalemini seç
    print('\nEN GÜÇLÜ EŞLEŞMELER')
    strong = frappe.db.sql("""
        SELECT name, item_name
        FROM tabItem
        WHERE LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
        ORDER BY name
    """, ('%teneke kutu a/9%', '%a/9 teneke%'), as_dict=True)
    for s in strong:
        print(f'- {s.name} | {s.item_name}')

if __name__ == '__main__':
    execute()
