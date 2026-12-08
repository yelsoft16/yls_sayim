import frappe


def execute():
    items = frappe.db.sql("""
        SELECT name, item_name, stock_uom
        FROM tabItem
        WHERE LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
        ORDER BY name
    """, ('%kiraz şekerleme%5/1%', '%kiraz sekerleme%5/1%', '%kiraz şekerleme%'), as_dict=True)

    if not items:
        print('| Ürün Kodu | Ürün Adı | Ambar | Adet |')
        print('|---|---|---|---:|')
        print('| - | Kayıt bulunamadı | - | 0.00 |')
        return

    print('| Ürün Kodu | Ürün Adı | Ambar | Adet |')
    print('|---|---|---|---:|')

    for it in items:
        if '5/1' not in (it.item_name or ''):
            continue
        bins = frappe.get_all('Bin', filters={'item_code': it.name}, fields=['warehouse', 'actual_qty'], order_by='warehouse asc')
        total = 0.0
        if bins:
            for b in bins:
                qty = float(b.actual_qty or 0)
                total += qty
                print(f'| {it.name} | {it.item_name} | {b.warehouse} | {qty:.2f} |')
            print(f'| {it.name} | {it.item_name} | **TOPLAM** | **{total:.2f}** |')
        else:
            print(f'| {it.name} | {it.item_name} | Kayıt yok | 0.00 |')
