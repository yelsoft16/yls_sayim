import frappe
from collections import defaultdict

# Vişne şurubu kodları: YMM 0001 (VİŞNE ŞURUBU), YMŞ K1 (KİRAZ ŞURUBU 70 BX), ve item_name'de "surup" geçenler
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%surup%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%serup%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%vişne şuru%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz surup%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%surup%'
""", as_dict=True)

print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
print('|---|---|---|')
for it in items:
    print(f'| {it["name"]} | {it["item_name"]} | {it["stock_uom"] or ""} |')

# Şurup olarak filtrelenecek kodlar
seker_codes = tuple(it['name'] for it in items) if items else ()
if not seker_codes:
    print('Vişne şurubu kodu bulunamadı')
    raise SystemExit

# Üretim belgeleri (Manufacture)
rows = frappe.db.sql("""
    SELECT
        se.posting_date,
        se.name AS evrak_no,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-01-01'
      AND sed.item_code IN %(codes)s
    ORDER BY se.posting_date ASC, se.creation ASC, sed.idx ASC
""", {"codes": seker_codes}, as_dict=True)

print('\n## Üretilen VİŞNE ŞURUPLARI')
print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Miktar | Birim |')
print('|---|---|---|---|---:|---|')

product_totals = defaultdict(float)
day_totals = defaultdict(float)
total = 0.0
for r in rows:
    qty = float(r['qty'] or 0)
    if r['t_warehouse']:  # sadece çıktılar
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['item_code']} | {r['item_name']} | {qty:.2f} | {r['uom'] or ''} |")
        product_totals[(r['item_code'], r['item_name'], r['uom'] or '')] += qty
        day_totals[r['posting_date']] += qty
        total += qty

print('\n## Günlük toplam')
print('| Tarih | Toplam |')
print('|---|---:|')
for tarih in sorted(day_totals.keys()):
    print(f'| {tarih} | {day_totals[tarih]:.2f} |')

print('\n## Ürün bazında toplam')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam |')
print('|---|---|---|---:|')
for (code, name, uom), qty in sorted(product_totals.items(), key=lambda x: -x[1]):
    print(f'| {code} | {name} | {uom} | {qty:.2f} |')

print(f'\nGenel toplam: {total:.2f}')
print(f'Evrak sayısı: {len({r["evrak_no"] for r in rows})}')
