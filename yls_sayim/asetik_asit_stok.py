import frappe


def execute():
    items = frappe.db.sql("""
        SELECT name, item_name, stock_uom
        FROM `tabItem`
        WHERE LOWER(item_name) LIKE %s OR LOWER(item_name) LIKE %s
           OR LOWER(name) LIKE %s OR LOWER(name) LIKE %s
        ORDER BY name
    """, (
        '%asetik asit%',
        '%asetik%',
        '%asetik asit%',
        '%asetik%',
    ), as_dict=True)

    if not items:
        print('Asetik asit içeren bir ürün bulunamadı.')
        return

    print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
    print('|---|---|---|')
    for it in items:
        print(f'| {it.name} | {it.item_name} | {it.stock_uom or ""} |')

    print('\n| Ürün Kodu | Ürün Adı | Ambar | Miktar |')
    print('|---|---|---|---:|')
    for it in items:
        bins = frappe.get_all('Bin', filters={'item_code': it.name}, fields=['warehouse', 'actual_qty'], order_by='warehouse asc')
        if not bins:
            print(f'| {it.name} | {it.item_name} | Kayıt yok | 0.00 |')
            continue
        total = 0.0
        for b in bins:
            qty = float(b.actual_qty or 0)
            total += qty
            print(f'| {it.name} | {it.item_name} | {b.warehouse} | {qty:.2f} |')
        print(f'| {it.name} | {it.item_name} | **TOPLAM** | **{total:.2f}** |')
