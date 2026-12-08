import frappe
from collections import defaultdict

# Tüm vişne mamulleri (kg/adet birimli) - sadece üretilen (t_warehouse)
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.item_code, sed.item_name, sed.qty, sed.uom
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.t_warehouse IS NOT NULL
      AND (sed.item_code LIKE 'MMV%' OR sed.item_code LIKE 'YMV%' OR sed.item_code LIKE 'YMM%' 
           OR sed.item_code LIKE 'HMDV%' OR sed.item_code LIKE 'MMD%' OR sed.item_code LIKE 'YMVP%'
           OR sed.item_code LIKE 'TM%')
    ORDER BY sed.item_code, se.posting_date
""", as_dict=True)

print(f'## TOPLAM VİŞNE MAMUL ÜRETİM KALEMİ: {len(se_list)}')

# Ürün bazlı - kg olarak
print('\n## ÜRÜN BAZLI ÜRETİM (KG)')
print('| Ürün Kodu - Ürün Adı | Miktar | Birim | Birim Ağırlık (kg) | Toplam (kg) |')
print('|---|---:|---|---:|---:|')

# Ürün ağırlıkları
product_weight = {
    'MMV 0001-1': 4.5,    # 5/1 konserve
    'MMV 0007': 4.5,      # 5/1 FURİKON
    'MMV 0004': 1.0,      # 1/1 konserve
    'MMV 0002': 5.0,      # 5/1 püre
    'MMV 0003': 5.0,      # 5/1 suyu
    'MMV 0003-1': 5.0,
    'MMV 0014': 5.0,
    'MMV 0016': 6.0,
    'MMD 0022': 5.0,
    'MMK 0028': 1.0,
    'MMK 0037': 5.0,
    'HMDV 0001': 15.0,
    'HMDV 0002': 15.0,
    'YMV 0002': 1.0, 'YMV 001': 1.0, 'YMVP 0001': 1.0,
    'YMM 0001': 1.0, 'YMM 0002': 1.0, 'YMM 0018': 1.0,
    'YMM 0012': 1.0, 'YMM 0015': 1.0, 'YMM 0019': 1.0,
    'TM 0001': 1.0, 'YMV 0001': 1.0,
}

prod_totals = defaultdict(float)
prod_qty = defaultdict(float)
for r in se_list:
    per_unit = product_weight.get(r['item_code'], 1.0)
    qty = float(r['qty'] or 0)
    prod_totals[(r['item_code'], r['item_name'])] += qty * per_unit
    prod_qty[(r['item_code'], r['item_name'])] += qty

for (code, name), total_kg in sorted(prod_totals.items(), key=lambda x: -x[1]):
    qty = prod_qty[(code, name)]
    per_unit = product_weight.get(code, 1.0)
    print(f"| {code} - {name} | {qty:,.2f} | - | {per_unit} | {total_kg:,.2f} |")

# Genel toplam
total_kg = sum(prod_totals.values())
print(f'\n## GENEL TOPLAM (Tüm Mamüller)')
print(f'- **Toplam mamul girişi: {total_kg:,.2f} kg**')

# Sadece 5/1 ve 1/1 konserve (ana ürünler)
print('\n## SADECE KONSERVE ÜRETİMİ (5/1 + 1/1)')
konserve_kodlari = ['MMV 0001-1', 'MMV 0007', 'MMV 0004']
konserve_toplam = 0.0
for (code, name), total_kg in prod_totals.items():
    if code in konserve_kodlari:
        konserve_toplam += total_kg
        print(f"- {code} - {name}: {total_kg:,.2f} kg")
print(f"- **Toplam konserve: {konserve_toplam:,.2f} kg**")

# Sadece sıvı/yan ürünler
print('\n## SADECE YAN ÜRÜN (Püre, Suyu, Şurup, 2. Boy)')
yan_urunler = [k for k in prod_totals.keys() if k[0].startswith(('YMV', 'YMM', 'YMVP'))]
yan_toplam = 0.0
for (code, name), total_kg in sorted(prod_totals.items(), key=lambda x: -x[1]):
    if code in yan_urunler:
        yan_toplam += total_kg
        print(f"- {code} - {name}: {total_kg:,.2f} kg")
print(f"- **Toplam yan ürün: {yan_toplam:,.2f} kg**")

# Dolguluk/Reçellik
print('\n## DOLGULUK + REÇELLİK')
dol_re_toplam = 0.0
for (code, name), total_kg in sorted(prod_totals.items(), key=lambda x: -x[1]):
    if code.startswith('HMDV') or code.startswith('MMD'):
        dol_re_toplam += total_kg
        print(f"- {code} - {name}: {total_kg:,.2f} kg")
print(f"- **Toplam dolguluk/reçellik: {dol_re_toplam:,.2f} kg**")
