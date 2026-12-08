import frappe
from collections import defaultdict

# Sadece HMDV 0001 ve HMDV 0002'yi filtrelemek için
hmdv_codes = ('HMDV 0001', 'HMDV 0002')

# Bu ürünlerin olduğu TÜM üretim evrakları
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code IN %s
      )
    ORDER BY se.posting_date
""", (hmdv_codes,), as_dict=True)

print(f'## DOLGULUK ve REÇELLİK VİŞNE ÜRETEN EVRAKLAR: {len(se_list)}\n')

# Gerçek ağırlıklar
product_weight = {
    'MMV 0001-1': 4.5, 'MMV 0007': 4.5, 'MMV 0004': 1.0,
    'MMV 0002': 5.0, 'MMV 0003': 5.0, 'MMV 0003-1': 5.0,
    'MMV 0014': 5.0, 'MMV 0016': 6.0, 'MMD 0022': 5.0,
    'MMK 0028': 1.0, 'MMK 0037': 5.0,
    'HMDV 0001': 15.0, 'HMDV 0002': 15.0,
    'YMV 0002': 1.0, 'YMV 001': 1.0, 'YMVP 0001': 1.0,
    'YMM 0001': 1.0, 'YMM 0002': 1.0, 'YMM 0018': 1.0,
    'YMM 0012': 1.0, 'YMM 0015': 1.0, 'YMM 0019': 1.0,
    'TM 0001': 1.0, 'YMV 0001': 1.0,
}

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
            if it['item_code'] == 'HMV 0001':
                sapli_used += float(it['qty'] or 0)
            elif it['item_code'] == 'HMV 0002':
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
        'products': products,
        'total_product_kg': total_product_kg
    })

# Evrak bazında göster
print('## EVRAK BAZINDA DETAY')
for d in evrak_data:
    print(f"\n### {d['evrak']} - {d['tarih']}")
    print('| Yön | Ürün Kodu - Ürün Adı | Miktar | Birim | Birim Ağırlık | Toplam (kg) |')
    print('|---|---|---:|---|---:|---:|')
    for code, name, qty, per_unit, total_kg in d['products']:
        yon = "ÜRETİLEN"
        print(f"| {yon} | {code} - {name} | {qty:,.2f} | - | {per_unit} | {total_kg:,.2f} |")

# Ürün bazlı toplam
print('\n\n## ÜRÜN BAZLI TOPLAM (HMDV 0001 + HMDV 0002 ÜRETEN EVRAKLARDAN)')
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

print('| Ürün Kodu - Ürün Adı | Toplam Miktar | Birim | Birim Ağırlık | Toplam Ağırlık (kg) |')
print('|---|---:|---|---:|---:|')
for code in sorted(prod_totals.keys(), key=lambda x: -prod_totals[x]):
    qty = prod_qty[code]
    per_unit = prod_w[code]
    total_kg = prod_totals[code]
    name = prod_names[code]
    uom = prod_uom[code]
    print(f"| {code} - {name} | {qty:,.2f} | {uom} | {per_unit} | {total_kg:,.2f} |")
