import frappe
from collections import defaultdict

sapli = 'HMV 0001'
sapsiz = 'HMV 0002'
cekirdeksiz = 'TM 0001'

# Tüm sapsız+saplı+çekirdeksiz kullanan üretim evrakları
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE s_warehouse IS NOT NULL AND item_code IN (%s, %s, %s)
      )
    ORDER BY se.posting_date
""", (sapli, sapsiz, cekirdeksiz), as_dict=True)

print(f'## TOPLAM ÜRETİM EVRAKLARI: {len(se_list)}\n')

# Ürün ağırlıkları (1 kutu/kg için)
# Standart tahmini: 5/1 kutu ~5 kg, 1/1 kutu ~1 kg, kg ürünler direkt kg
product_weight = {
    'MMV 0001-1': 5.0,    # VİŞNE KONSERVESİ 5/1 Kg TNK
    'MMV 0007': 5.0,      # VİŞNE KONSERVESİ 5/1 Kg (FURİKON)
    'MMV 0004': 1.0,      # VİŞNE KONSERVESİ 1/1 Kg TNK
    'MMV 0002': 5.0,      # VİŞNE PÜRE 5/1 Kg TNK
    'MMV 0003': 5.0,      # VİŞNE SUYU 5/1 Kg TNK
    'MMV 0003-1': 5.0,    # ŞEKERLİ VİŞNE SUYU 5/1 Kg TNK
    'YMV 0002': 1.0,      # 2. BOY VİŞNE (kg bazlı)
    'YMV 001': 1.0,       # VİŞNE SUYU (kg)
    'YMVP 0001': 1.0,     # VİŞNE PÜRE (kg)
    'YMM 0001': 1.0,      # VİŞNE ŞURUBU (kg)
    'HMDV 0001': 5.0,     # DOLGULUK VİŞNE
    'HMDV 0002': 5.0,     # REÇELLİK VİŞNE
    'MMD 0022': 5.0,      # MEYVELİ DOLGU VİŞNE A/9
    'YMM 0002': 1.0,      # KİRAZ SOLÜSYONU
    'YMM 0018': 1.0,      # SAPLI KİRAZ SOLÜSYONDA
    'YMM 0012': 1.0,      # FURUTTİLİK ÇEKİRDEKSİZ SOLÜSYONDA KİRAZ
    'YMM 0015': 1.0,      # ÇEKİRDEKSİZ KİRAZ
    'YMM 0019': 1.0,      # FURUTTİLİK KİRAZ ŞEKERLEME
    'TM 0001': 1.0,       # ÇEKİRDEKSİZ VİŞNE
    'YMV 0001': 1.0,      # AYIKLANMIŞ VİŞNE
    'MMK 0028': 1.0,      # KİRAZ ŞEKERLEME 1/1
    'MMK 0037': 1.0,      # KİRAZ ŞEKERLEME 5/1
    'MMV 0014': 5.0,      # ŞEKERSİZ VİŞNE PÜRELİ DOLGU 5/1
    'MMV 0016': 5.0,      # MEYVELİ DOLGU PREMİUM VİŞNE 6/1
}

# Her evrakta üretilen ürünleri ve ağırlıklarını topla
evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)
    
    sapli_used = 0.0
    sapsiz_used = 0.0
    cekirdeksiz_used = 0.0
    products = []  # (code, qty, weight_per_unit, total_kg)
    
    for it in items:
        if it['s_warehouse']:
            if it['item_code'] == sapli:
                sapli_used += float(it['qty'] or 0)
            elif it['item_code'] == sapsiz:
                sapsiz_used += float(it['qty'] or 0)
            elif it['item_code'] == cekirdeksiz:
                cekirdeksiz_used += float(it['qty'] or 0)
        if it['t_warehouse']:
            code = it['item_code']
            qty = float(it['qty'] or 0)
            per_unit = product_weight.get(code, 1.0)
            total_kg = qty * per_unit
            products.append((code, qty, per_unit, total_kg))
    
    total_product_kg = sum(p[3] for p in products)
    
    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'sapli': sapli_used,
        'sapsiz': sapsiz_used,
        'cekirdeksiz': cekirdeksiz_used,
        'total_raw': sapli_used + sapsiz_used + cekirdeksiz_used,
        'products': products,
        'total_product_kg': total_product_kg
    })

# Ürün bazlı toplam
print('## ÜRÜN BAZLI TOPLAM ÜRETİM')
prod_totals = defaultdict(float)
prod_qty_totals = defaultdict(float)
prod_weight = defaultdict(float)
for d in evrak_data:
    for code, qty, per_unit, total_kg in d['products']:
        prod_totals[code] += total_kg
        prod_qty_totals[code] += qty
        prod_weight[code] = per_unit

print('| Ürün Kodu | Toplam Miktar | Birim | Birim Ağırlık | Toplam Ağırlık (kg) |')
print('|---|---:|---|---:|---:|')
for code in sorted(prod_totals.keys(), key=lambda x: -prod_totals[x]):
    qty = prod_qty_totals[code]
    per_unit = product_weight[code]
    total_kg = prod_totals[code]
    print(f"| {code} | {qty:.2f} | - | {per_unit} | {total_kg:.2f} |")

# Toplam
total_raw = sum(d['total_raw'] for d in evrak_data)
total_product_kg = sum(d['total_product_kg'] for d in evrak_data)
print(f'\n- **Toplam hammadde (saplı+sapsız+çekirdeksiz):** {total_raw:.2f} kg')
print(f'- **Toplam üretilen ağırlık:** {total_product_kg:.2f} kg')
print(f'- **Fire (buharlaşma vs.):** {total_raw - total_product_kg:.2f} kg ({100 * (total_raw - total_product_kg) / total_raw:.2f}%)')

# Sadece sapsız+saplı
total_sapli_sapsiz = sum(d['sapli'] + d['sapsiz'] for d in evrak_data)
total_cekirdeksiz = sum(d['cekirdeksiz'] for d in evrak_data)
print(f'\n- **Saplı + Sapsız:** {total_sapli_sapsiz:.2f} kg')
print(f'- **Çekirdeksiz (TM 0001):** {total_cekirdeksiz:.2f} kg')
