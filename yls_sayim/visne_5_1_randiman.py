import frappe
from collections import defaultdict

# Vişne konservesi 5/1 ürünleri
finished_codes = ('MMV 0001-1',)  # Yalnız standart vişne 5/1
excluded_codes = ('MMV 0007',)     # Hariç tutulan FURİKON vişne 5/1
# Sapsız vişne hammadde kodu
raw_code = 'HMV 0002'

# 1) Üretilen vişne konservesi 5/1 miktarını üretim belgelerinden al
finished_rows = frappe.db.sql("""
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
      AND sed.item_code IN %(codes)s
    ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
""", {"codes": finished_codes}, as_dict=True)

# 2) Bu üretim belgelerinde kullanılan SAPSIZ VİŞNE (HMV 0002) miktarları
evrak_list = [r['evrak_no'] for r in finished_rows]

raw_by_evrak = {}
if evrak_list:
    raw_rows = frappe.db.sql("""
        SELECT
            se.name AS evrak_no,
            se.posting_date AS tarih,
            sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN %(names)s
          AND sed.item_code = %(raw_code)s
          AND sed.s_warehouse IS NOT NULL
        ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC
    """, {"names": tuple(evrak_list), "raw_code": raw_code}, as_dict=True)
    for r in raw_rows:
        raw_by_evrak[r['evrak_no']] = raw_by_evrak.get(r['evrak_no'], 0.0) + float(r.qty or 0)

# 3) Günlük özet
day_finished = defaultdict(float)
day_raw = defaultdict(float)
evrak_finished = defaultdict(float)
evrak_raw = defaultdict(float)
evrak_tarih = {}
for r in finished_rows:
    qty = float(r.qty or 0)
    day_finished[r['tarih']] += qty
    evrak_finished[r['evrak_no']] += qty
    evrak_tarih[r['evrak_no']] = r['tarih']

for evrak, raw_q in raw_by_evrak.items():
    evrak_raw[evrak] = raw_q
    day_raw[evrak_tarih[evrak]] += raw_q

print('| Tarih | Evrak No | Üretim (5/1 adet) | Sapsız Vişne (kg) | Randıman (kg/adet) |')
print('|---|---|---:|---:|---:|')

total_finished = 0.0
total_raw = 0.0
for r in finished_rows:
    qty = float(r.qty or 0)
    raw_q = evrak_raw.get(r['evrak_no'], 0.0)
    finished_total = evrak_finished.get(r['evrak_no'], 0.0)
    rand = (raw_q / finished_total) if finished_total else 0.0
    print(f"| {r['tarih']} | {r['evrak_no']} | {qty:.2f} | {raw_q:.2f} | {rand:.4f} |")

total_finished = sum(evrak_finished.values())
total_raw = sum(evrak_raw.values())

print('\n## Günlük özet')
print('| Tarih | Üretim (5/1) | Sapsız Vişne (kg) | Randıman |')
print('|---|---:|---:|---:|')
for tarih in sorted(set(list(day_finished.keys()) + list(day_raw.keys()))):
    f = day_finished.get(tarih, 0.0)
    rm = day_raw.get(tarih, 0.0)
    rand = rm / f if f else 0
    print(f'| {tarih} | {f:.2f} | {rm:.2f} | {rand:.4f} |')

print('\n## GENEL')
print(f'- Toplam üretim (5/1 adet): {total_finished:.2f}')
print(f'- Toplam sapsız vişne (kg): {total_raw:.2f}')
if total_finished:
    rand = total_raw / total_finished
    print(f'- **Vişne randımanı: {rand:.4f} kg/adet**')
    print(f'- 1 kutu vişne konserve 5/1 için ortalama {rand:.4f} kg vişne hammaddesi kullanılıyor.')
else:
    print('- Üretim kaydı bulunamadı.')
