import frappe
from collections import defaultdict

# Tüm vişne ile ilgili item'lar (saplı, sapsız, çekirdeksiz, vs.)
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE name IN ('HMV 0001', 'HMV 0002', 'TM 0001', 'HMŞ 0001')
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
""", as_dict=True)

print('## VİŞNE İLE İLGİLİ ÜRÜNLER')
print('| Ürün Kodu - Ürün Adı | Stok Birimi |')
print('|---|---|')
for it in items:
    print(f"| {it['name']} - {it['item_name']} | {it['stock_uom'] or ''} |")

# Tüm vişne kodları
visne_codes = tuple(it['name'] for it in items)
print(f'\nToplam: {len(items)} ürün')

# TÜM FATURALAR (2026 yılı)
print('\n## TÜM VİŞNE FATURALARI (2026)')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, p.bill_date, c.item_code, c.item_name, c.qty, c.uom, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code IN %(codes)s
      AND p.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
    ORDER BY c.item_code, p.posting_date
""", {"codes": visne_codes}, as_dict=True)

print(f'Fatura kalem sayısı: {len(fat_rows)}')

# Tedarikçi-ürün bazlı toplam
supplier_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0, 'fatura_count': 0, 'items': set()})
item_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0})
fatura_set = set()

for r in fat_rows:
    fatura_set.add(r['name'])
    supplier = r['supplier_name']
    item = r['item_code']
    qty = float(r['qty'] or 0)
    amount = float(r['amount'] or 0)
    supplier_totals[supplier]['qty'] += qty
    supplier_totals[supplier]['amount'] += amount
    supplier_totals[supplier]['items'].add(item)
    if r['name'] not in supplier_totals[supplier].get('faturalar', set()):
        supplier_totals[supplier]['fatura_count'] = supplier_totals[supplier].get('fatura_count', 0) + 1
    item_totals[item]['qty'] += qty
    item_totals[item]['amount'] += amount

# Ürün bazlı özet
print('\n## ÜRÜN BAZLI TOPLAM')
print('| Ürün Kodu - Ürün Adı | Birim | Toplam Miktar | Toplam Tutar (TL) | Ortalama Fiyat |')
print('|---|---|---:|---:|---:|')
for code, data in sorted(item_totals.items(), key=lambda x: -x[1]['qty']):
    item_name = next((it['item_name'] for it in items if it['name'] == code), code)
    uom = next((it['stock_uom'] for it in items if it['name'] == code), '')
    avg = data['amount'] / data['qty'] if data['qty'] else 0
    print(f"| {code} - {item_name} | {uom} | {data['qty']:,.2f} | {data['amount']:,.2f} | {avg:,.4f} |")

# Tedarikçi bazlı özet
print('\n## TEDARİKÇİ BAZLI TOPLAM')
print('| Tedarikçi | Fatura Sayısı | Ürünler | Toplam Miktar (kg) | Toplam Tutar (TL) |')
print('|---|---:|---|---:|---:|')
for sup, data in sorted(supplier_totals.items(), key=lambda x: -x[1]['amount']):
    items_str = ', '.join(data['items'])
    print(f"| {sup} | {data['fatura_count']} | {items_str} | {data['qty']:,.2f} | {data['amount']:,.2f} |")

# Tüm faturalar detay
print('\n## FATURA DETAY (TÜM VİŞNE)')
print('| Tarih | Evrak No | Bill No | Tedarikçi | Ürün | Miktar | Birim | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---:|---|---:|---:|')
for r in fat_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['qty'] or 0):,.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):,.2f} | {float(r['amount'] or 0):,.2f} |")

# Genel toplam
total_qty = sum(data['qty'] for data in item_totals.values())
total_amount = sum(data['amount'] for data in item_totals.values())
print(f'\n## GENEL TOPLAM')
print(f'- **Fatura sayısı:** {len(fatura_set)}')
print(f'- **Toplam miktar:** {total_qty:,.2f}')
print(f'- **Toplam tutar:** {total_amount:,.2f} TL')
print(f'- **Ortalama birim fiyat:** {total_amount / total_qty if total_qty else 0:,.4f} TL/kg')
