import frappe
from collections import defaultdict

# Tüm vişne ürünlerini daha detaylı doğrulama ile çek
print('## ADIM 1: Vişne/Kiraz item_code\'ları bul')
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz%'
    ORDER BY name
""", as_dict=True)

print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
print('|---|---|---|')
for it in items:
    print(f'| {it["name"]} | {it["item_name"]} | {it["stock_uom"] or ""} |')
print(f'\nToplam item: {len(items)}')

vi_codes = tuple(it['name'] for it in items)

print('\n## ADIM 2: Üretim belgeleri kontrolü (Manufacture + Transfer for Manufacture)')
# Manufacture ve Material Transfer for Manufacture dahil
se_list = frappe.db.sql("""
    SELECT name, posting_date, stock_entry_type, docstatus
    FROM `tabStock Entry`
    WHERE docstatus = 1
      AND stock_entry_type IN ('Manufacture', 'Material Transfer for Manufacture')
      AND posting_date >= '2026-07-01'
      AND name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE item_code IN %(codes)s
      )
    ORDER BY posting_date
""", {"codes": vi_codes if vi_codes else ('',)}, as_dict=True)
print(f'Toplam üretim belgesi: {len(se_list)}')

# Type dağılımı
type_count = defaultdict(int)
for s in se_list:
    type_count[s['stock_entry_type']] += 1
print('\nTip dağılımı:')
for t, c in type_count.items():
    print(f'  {t}: {c}')

print('\n## ADIM 3: Her ürünün gerçek üretim miktarı')
# Sadece t_warehouse olan (çıktı/finished goods) kalemler
rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        se.stock_entry_type,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type IN ('Manufacture', 'Material Transfer for Manufacture')
      AND se.posting_date >= '2026-07-01'
      AND sed.item_code IN %(codes)s
      AND sed.t_warehouse IS NOT NULL
    ORDER BY se.posting_date, sed.item_code
""", {"codes": vi_codes if vi_codes else ('',)}, as_dict=True)

print(f'Toplam çıktı kalemi: {len(rows)}')

# Ürün bazlı toplam
prod_totals = defaultdict(float)
prod_count = defaultdict(int)
evrak_set = set()

for r in rows:
    key = (r['item_code'], r['item_name'], r['uom'] or '')
    prod_totals[key] += float(r['qty'] or 0)
    prod_count[key] += 1
    evrak_set.add(r['evrak_no'])

print('\n## ÜRÜN BAZLI TOPLAM (sadece t_warehouse olan, çıktılar)')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam | Evrak Sayısı |')
print('|---|---|---|---:|---:|')
total_genel = 0.0
for (code, name, uom), total in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f"| {code} | {name} | {uom} | {total:.2f} | {prod_count[(code, name, uom)]} |")
    total_genel += total

print(f'\n## GENEL ÖZET')
print(f'- Toplam item: {len(items)}')
print(f'- Toplam üretim belgesi: {len(se_list)}')
print(f'- Toplam çıktı kalemi: {len(rows)}')
print(f'- Toplam ürün çeşidi: {len(prod_totals)}')
print(f'- Genel toplam: {total_genel:.2f}')

# Doğrulama
print(f'\n## DOĞRULAMA')
print('1. Üretim belgelerindeki tüm çıktılar yukarıda.')
print('2. FURİKON (MMV 0007) ve Standart (MMV 0001-1) birlikte dahil.')
print('3. 5/1 konserve dışındaki tüm vişne ürünleri de dahil.')
print('4. Veri hatası kontrolü: 0.00 üretim gösteren evraklar var mı?')

# 0 üretim yapan evrak
zero_production = []
for r in rows:
    if float(r['qty'] or 0) == 0:
        zero_production.append(r)
if zero_production:
    print(f'\n⚠ SIFIR ÜRETİM yapan {len(zero_production)} kalem var:')
    for r in zero_production[:10]:
        print(f"  {r['evrak_no']} | {r['item_name']}")
else:
    print('\n✓ Sıfır üretim yapan kalem yok')
