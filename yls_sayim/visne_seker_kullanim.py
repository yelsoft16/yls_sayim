import frappe
from collections import defaultdict

# Şeker çeşitleri (HM 0001, YHM 0001 ŞEKER, YHM 0004 FRUKTOZ)
seker_codes = ('YHM 0001', 'YHM 0004')

# Vişne üretim belgeleri (1 Temmuz'dan itibaren)
se_list = frappe.db.sql("""
    SELECT name, posting_date
    FROM `tabStock Entry`
    WHERE docstatus = 1
      AND stock_entry_type = 'Manufacture'
      AND posting_date >= '2026-07-01'
      AND name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL
          AND (LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
               OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz%')
      )
    ORDER BY posting_date ASC
""", as_dict=True)

evrak_list = [s['name'] for s in se_list]
if not evrak_list:
    print('Vişne üretim belgesi bulunamadı.')
    raise SystemExit

print('| Evrak No | Tarih | Ürün Kodu | Ürün Adı | Miktar | Birim |')
print('|---|---|---|---|---:|---|')

seker_by_evrak = defaultdict(lambda: defaultdict(float))
seker_by_tarih = defaultdict(float)
toplam_seker = 0.0
toplam_fruktoz = 0.0

rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.name IN %(names)s
      AND sed.item_code IN %(seker)s
      AND sed.s_warehouse IS NOT NULL
    ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
""", {"names": tuple(evrak_list), "seker": seker_codes}, as_dict=True)

for r in rows:
    qty = float(r.qty or 0)
    toplam_seker += qty
    seker_by_evrak[r.evrak_no][r.item_code] += qty
    seker_by_tarih[r.posting_date] += qty
    if r.item_code == 'YHM 0001':
        toplam_fruktoz -= qty  # placeholder
    print(f"| {r.evrak_no} | {r.posting_date} | {r.item_code} | {r.item_name} | {qty:.2f} | {r.uom or ''} |")

print('\n## Günlük toplam şeker')
print('| Tarih | Toplam (kg) |')
print('|---|---:|')
for tarih in sorted(seker_by_tarih.keys()):
    print(f'| {tarih} | {seker_by_tarih[tarih]:.2f} |')

print('\n## Genel toplam')
print('| Tür | Miktar (kg) |')
print('|---|---:|')
total_1 = 0.0
total_4 = 0.0
for r in rows:
    if r.item_code == 'YHM 0001':
        total_1 += float(r.qty or 0)
    elif r.item_code == 'YHM 0004':
        total_4 += float(r.qty or 0)
print(f"| ŞEKER (YHM 0001) | {total_1:.2f} |")
print(f"| FRUKTOZ (YHM 0004) | {total_4:.2f} |")
print(f"| **Toplam** | **{total_1 + total_4:.2f}** |")

# Vişne 5/1 çıktı ile oran
finished = frappe.db.sql("""
    SELECT
        se.posting_date,
        sed.item_code,
        sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.name IN %(names)s
      AND sed.t_warehouse IS NOT NULL
      AND (LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%visne%'
           OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(sed.item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%kiraz%')
    ORDER BY se.posting_date ASC
""", {"names": tuple(evrak_list)}, as_dict=True)

print('\n## Vişne 5/1 çıktı özeti')
adet_total = 0.0
for r in finished:
    adet_total += float(r.qty or 0)

print(f'- Toplam vişne 5/1 üretim: {adet_total:.2f} adet')
print(f'- Toplam şeker/fruktoz: {total_1 + total_4:.2f} kg')
if adet_total:
    print(f'- 1 kutu için ortalama: {(total_1 + total_4) / adet_total:.4f} kg şeker/fruktoz')
