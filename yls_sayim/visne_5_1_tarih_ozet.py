import frappe
from collections import defaultdict

rows = frappe.db.sql("""
    SELECT
        se.posting_date AS tarih,
        se.name AS evrak_no,
        sed.item_code,
        sed.item_name,
        sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND sed.t_warehouse IS NOT NULL
      AND (
            LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE 'visne konservesi%'
         OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_code, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE 'visne%konservesi%'
      )
    ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
""", as_dict=True)

print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Adet |')
print('|---|---|---|---|---:|')

day_totals = defaultdict(float)
product_day_totals = defaultdict(float)
grand_total = 0.0
for r in rows:
    qty = float(r.qty or 0)
    grand_total += qty
    day_totals[r.tarih] += qty
    product_day_totals[(r.tarih, r.item_code, r.item_name)] += qty
    print(f"| {r.tarih} | {r.evrak_no} | {r.item_code} | {r.item_name} | {qty:.2f} |")

print('\n## Günlük toplam (tüm vişne 5/1 ürünleri)')
print('| Tarih | Toplam Adet |')
print('|---|---:|')
for tarih in sorted(day_totals.keys()):
    print(f'| {tarih} | {day_totals[tarih]:.2f} |')

print('\n## Günlük + Ürün bazlı toplam')
print('| Tarih | Ürün Kodu | Ürün Adı | Adet |')
print('|---|---|---|---:|')
for (tarih, code, name), qty in sorted(product_day_totals.items()):
    print(f'| {tarih} | {code} | {name} | {qty:.2f} |')

print(f'\nGenel toplam: {grand_total:.2f} adet')
print(f'Gün sayısı: {len(day_totals)}')
