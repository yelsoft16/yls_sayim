import frappe
from collections import defaultdict

rows = frappe.db.sql("""
    SELECT
        se.posting_date AS tarih,
        se.name AS evrak_no,
        se.owner AS evrak_owner,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom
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
    ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
""", as_dict=True)

print('| Tarih | Evrak No | İsim | Ürün Kodu | Ürün Adı | Adet | Birim |')
print('|---|---|---|---|---|---:|---|')

day_totals = defaultdict(float)
product_totals = defaultdict(float)
grand_total = 0.0
for r in rows:
    qty = float(r.qty or 0)
    grand_total += qty
    day_totals[r.tarih] += qty
    product_totals[(r.item_code, r.item_name, r.uom or '')] += qty
    owner = r.evrak_owner or ''
    isim = owner.split('@')[0] if '@' in owner else (owner or 'FURISAN')
    print(f"| {r.tarih} | {r.evrak_no} | {isim} | {r.item_code} | {r.item_name} | {qty:.2f} | {r.uom or ''} |")

print('\n## Günlük toplam (tüm vişne/kiraz ürünleri)')
print('| Tarih | Toplam |')
print('|---|---:|')
for tarih in sorted(day_totals.keys()):
    print(f'| {tarih} | {day_totals[tarih]:.2f} |')

print('\n## Ürün bazlı toplam')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam |')
print('|---|---|---|---:|')
for (code, name, uom), qty in sorted(product_totals.items(), key=lambda x: (-x[1], x[0][1])):
    print(f'| {code} | {name} | {uom} | {qty:.2f} |')

print(f'\nGenel toplam: {grand_total:.2f}')
print(f'Gün sayısı: {len(day_totals)}')
