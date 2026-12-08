import frappe
from collections import defaultdict

# Çekirdeksiz vişne (TM 0001) hammadde DEĞİL, sapsızdan üretilen ürün
# Hammadde sadece: SAPLI (HMV 0001) + SAPSIZ (HMV 0002)

# Gerçek ağırlıklar (senin tarifine göre)
product_weight = {
    'MMV 0001-1': 4.5,    # 5/1 konserve (4,5 kg)
    'MMV 0007': 4.5,      # 5/1 FURİKON
    'MMV 0004': 1.0,      # 1/1 konserve
    'MMV 0002': 5.0,      # 5/1 püre
    'MMV 0003': 5.0,      # 5/1 suyu
    'MMV 0003-1': 5.0,    # 5/1 şekerli suyu
    'MMV 0014': 5.0,
    'MMV 0016': 6.0,
    'MMD 0022': 5.0,
    'MMK 0028': 1.0,
    'MMK 0037': 5.0,
    'HMDV 0001': 15.0,    # DOLGULUK VİŞNE - 15 kg kova
    'HMDV 0002': 15.0,    # REÇELLİK VİŞNE - 15 kg kova
    'YMV 0002': 1.0, 'YMV 001': 1.0, 'YMVP 0001': 1.0,
    'YMM 0001': 1.0, 'YMM 0002': 1.0, 'YMM 0018': 1.0,
    'YMM 0012': 1.0, 'YMM 0015': 1.0, 'YMM 0019': 1.0,
    'TM 0001': 1.0, 'YMV 0001': 1.0,
}

# Çekirdeksiz vişne hammadde olarak sayılmaz
sapli = 'HMV 0001'
sapsiz = 'HMV 0002'

# Sadece saplı + sapsız kullanan üretim evrakları
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE s_warehouse IS NOT NULL AND item_code IN (%s, %s)
      )
    ORDER BY se.posting_date
""", (sapli, sapsiz), as_dict=True)

evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)

    sapli_used = 0.0
    sapsiz_used = 0.0
    products = []

    for it in items:
        if it['s_warehouse']:
            if it['item_code'] == sapli:
                sapli_used += float(it['qty'] or 0)
            elif it['item_code'] == sapsiz:
                sapsiz_used += float(it['qty'] or 0)
        if it['t_warehouse']:
            code = it['item_code']
            qty = float(it['qty'] or 0)
            per_unit = product_weight.get(code, 1.0)
            total_kg = qty * per_unit
            products.append((code, it['item_name'], qty, per_unit, total_kg))

    total_product_kg = sum(p[4] for p in products)

    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'sapli': sapli_used,
        'sapsiz': sapsiz_used,
        'total_raw': sapli_used + sapsiz_used,
        'products': products,
        'total_product_kg': total_product_kg
    })

# Ürün bazlı toplam
print('## ÜRÜN BAZLI TOPLAM ÜRETİM (1-31 Temmuz 2026)')
print('(Çekirdeksiz vişne hammadde değil, üründür)')
print('| Ürün Kodu - Ürün Adı | Toplam Miktar (ADET/Kg) | Birim | Birim Ağırlık (kg) | Toplam Ağırlık (kg) |')
print('|---|---:|---|---:|---:|')

prod_totals = defaultdict(float)
prod_qty = defaultdict(float)
prod_names = {}
prod_w = {}
prod_uom = {}
for d in evrak_data:
    for code, name, qty, per_unit, total_kg in d['products']:
        prod_totals[code] += total_kg
        prod_qty[code] += qty
        prod_names[code] = name
        prod_w[code] = per_unit
        prod_uom[code] = 'ADET' if per_unit > 1.0 or code.startswith('MMV') or code.startswith('MMK') or code.startswith('MMD') or code.startswith('HMDV') else 'Kg'

for code in sorted(prod_totals.keys(), key=lambda x: -prod_totals[x]):
    qty = prod_qty[code]
    per_unit = prod_w[code]
    total_kg = prod_totals[code]
    name = prod_names[code]
    uom = prod_uom[code]
    print(f"| {code} - {name} | {qty:,.2f} | {uom} | {per_unit} | {total_kg:,.2f} |")

# Toplam
total_raw = sum(d['total_raw'] for d in evrak_data)
total_product_kg = sum(d['total_product_kg'] for d in evrak_data)
total_sapli = sum(d['sapli'] for d in evrak_data)
total_sapsiz = sum(d['sapsiz'] for d in evrak_data)

print(f'\n## GENEL ÖZET (DÜZELTİLMİŞ)')
print(f'| Kategori | Toplam (kg) |')
print(f'|---|---:|')
print(f'| **Saplı vişne (HMV 0001 - VİŞNE)** | {total_sapli:,.2f} |')
print(f'| **Sapsız vişne (HMV 0002 - SAPSIZ VİŞNE)** | {total_sapsiz:,.2f} |')
print(f'| **TOPLAM HAMMADDE (saplı + sapsız)** | **{total_raw:,.2f}** |')
print(f'| **TOPLAM ÜRETİLEN (ürün ağırlığı)** | **{total_product_kg:,.2f}** |')
print(f'| Fark (Fire/Su/Buharlaşma) | {total_raw - total_product_kg:,.2f} kg |')
