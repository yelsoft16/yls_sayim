import frappe
from collections import defaultdict

# Tüm vişne ürünlerini (Manufacture) göster
rows = frappe.db.sql("""
    SELECT
        se.posting_date,
        se.name AS evrak_no,
        se.owner,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND sed.t_warehouse IS NOT NULL
      AND (
        LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
        OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz%'
      )
    ORDER BY se.posting_date, se.creation, sed.idx
""", as_dict=True)

print('# TÜM ÜRETİLEN VİŞNE ÜRÜNLERİ (1 Temmuz 2026+)')
print()

# Ürün bazlı özet
prod_totals = defaultdict(float)
prod_count = defaultdict(int)
day_totals = defaultdict(float)
evrak_set = set()

for r in rows:
    key = (r['item_code'], r['item_name'], r['uom'] or '')
    prod_totals[key] += float(r['qty'] or 0)
    prod_count[key] += 1
    day_totals[r['posting_date']] += float(r['qty'] or 0)
    evrak_set.add(r['evrak_no'])

print('## ÜRÜN BAZLI TOPLAM')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam | Evrak Sayısı |')
print('|---|---|---|---:|---:|')
for (code, name, uom), total in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f"| {code} | {name} | {uom} | {total:.2f} | {prod_count[(code, name, uom)]} |")

print('\n## GÜNLÜK TOPLAM')
print('| Tarih | Toplam |')
print('|---|---:|')
for tarih in sorted(day_totals.keys()):
    print(f'| {tarih} | {day_totals[tarih]:.2f} |')

print('\n## EVRAK BAZINDA DETAY')
print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Miktar | Birim |')
print('|---|---|---|---|---:|---|')
for r in rows:
    print(f"| {r['posting_date']} | {r['evrak_no']} | {r['item_code']} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} |")

print(f'\n## GENEL')
print(f'- Toplam evrak: {len(evrak_set)}')
print(f'- Toplam kalem: {len(rows)}')
print(f'- Toplam ürün çeşidi: {len(prod_totals)}')
print(f'- Genel toplam: {sum(prod_totals.values()):.2f}')
