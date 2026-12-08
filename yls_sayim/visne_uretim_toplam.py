import frappe
from collections import defaultdict

# 1) Tüm vişne/kiraz item'ları bul (sadece stok kodu içinde "visne" veya "kiraz" geçen)
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz%'
    ORDER BY name
""", as_dict=True)

# Sadece gerçek üretim çıktıları (hammadde, etiket, kutu, ambalaj hariç)
# finished good item'lar (MM*, YM*, YMM, YMV, YMVP, HMDV, TM, MMD)
finished_prefixes = ('MMV', 'MMK', 'MMD', 'YMM', 'YMV', 'YMVP', 'YMS', 'HMDV', 'TM')

finished_items = [it for it in items if any(it['name'].startswith(p) for p in finished_prefixes)]

print('## ADIM 1: Vişne/Kiraz Bitmiş Ürün Item\'ları')
print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
print('|---|---|---|')
for it in finished_items:
    print(f'| {it["name"]} | {it["item_name"]} | {it["stock_uom"] or ""} |')

print(f'\nToplam bitmiş ürün: {len(finished_items)}')

# 2) Üretim belgelerini çek (Stock Entry - Manufacture)
codes = tuple(it['name'] for it in finished_items)
if not codes:
    print('Bitmiş ürün bulunamadı')
    raise SystemExit

rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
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
      AND sed.item_code IN %(codes)s
      AND sed.t_warehouse IS NOT NULL
    ORDER BY sed.item_code, se.posting_date
""", {"codes": codes}, as_dict=True)

print(f'\nToplam üretim kalemi: {len(rows)}')
evrak_set = set(r['evrak_no'] for r in rows)
print(f'Toplam üretim evrağı: {len(evrak_set)}')

# 3) Ürün bazlı toplam üretim
print('\n## ADIM 2: ÜRÜN BAZLI TOPLAM ÜRETİM')
prod_totals = defaultdict(float)
prod_count = defaultdict(int)
for r in rows:
    key = (r['item_code'], r['item_name'], r['uom'] or '')
    prod_totals[key] += float(r['qty'] or 0)
    prod_count[key] += 1

print('| Ürün Kodu | Ürün Adı | Birim | Toplam Üretim | Evrak Sayısı |')
print('|---|---|---|---:|---:|')
for (code, name, uom), total in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f"| {code} | {name} | {uom} | {total:.2f} | {prod_count[(code, name, uom)]} |")

# 4) Konserve ürünleri özeti (5/1 + 1/1)
print('\n## ADIM 3: KONSERVE ÜRÜNLERİ ÖZETİ (5/1 + 1/1)')
konserve_codes = ('MMV 0001-1', 'MMV 0007', 'MMV 0004', 'MMV 0001')
for c in konserve_codes:
    matching = [r for r in rows if r['item_code'] == c]
    total = sum(float(r['qty']) for r in matching)
    if total > 0:
        print(f"- {c} ({next((r['item_name'] for r in matching if r['item_code'] == c), '')}): {total:.0f} adet ({len(matching)} evrak)")

# 5) Şurup/Solüsyon özeti
print('\n## ADIM 4: ŞURUP/SOLÜSYON ÖZETİ')
surupler = [k for k in prod_totals.keys() if k[0].startswith('YMM')]
for (code, name, uom), total in sorted(surupler, key=lambda x: -prod_totals[x]):
    print(f"- {code} ({name}): {total:.2f} {uom}")

# 6) Yan ürünler
print('\n## ADIM 5: YAN ÜRÜNLER (Püre, Suyu, 2. Boy, vs.)')
yan_urunler = [k for k in prod_totals.keys() if k[0].startswith(('YMV', 'YMVP', 'HMDV', 'MMD', 'TM', 'MMV 0002', 'MMV 0003', 'MMV 0003-1', 'MMK'))]
for (code, name, uom), total in sorted(yan_urunler, key=lambda x: -prod_totals[x]):
    print(f"- {code} ({name}): {total:.2f} {uom}")

# 7) Toplam
print('\n## ADIM 6: GENEL TOPLAM ÜRETİM')
print(f"- Toplam evrak: {len(evrak_set)}")
print(f"- Toplam kalem: {len(rows)}")
print(f"- Toplam ürün çeşidi: {len(prod_totals)}")
print(f"- Farklı birimlerle toplam: {sum(prod_totals.values()):.2f}")
