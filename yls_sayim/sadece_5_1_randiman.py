import frappe
from collections import defaultdict

raw_code = 'HMV 0002'
konserve_codes = ('MMV 0001-1', 'MMV 0007')

se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE s_warehouse IS NOT NULL AND item_code = %(raw)s
      )
    ORDER BY se.posting_date
""", {"raw": raw_code}, as_dict=True)

raw_by_evrak = defaultdict(float)
konserve_by_evrak = defaultdict(float)
all_output_by_evrak = defaultdict(list)
sadece_5_1_evraklar = []

for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)

    raw = 0.0
    konserve = 0.0
    all_out = []
    has_other_output = False
    for r in items:
        if r['item_code'] == raw_code and r['s_warehouse']:
            raw += float(r['qty'] or 0)
        if r['t_warehouse']:
            qty = float(r['qty'] or 0)
            all_out.append((r['item_code'], r['item_name'], qty, r['uom'] or ''))
            if r['item_code'] in konserve_codes:
                konserve += qty
            else:
                has_other_output = True

    raw_by_evrak[s['name']] = raw
    konserve_by_evrak[s['name']] = konserve
    all_output_by_evrak[s['name']] = all_out
    if not has_other_output and konserve > 0:
        sadece_5_1_evraklar.append(s['name'])

print('# ==========================================')
print('# 5/1 KONSERVE RANDIMAN (SADECE 5/1 ÜRETİLEN EVRAKLAR)')
print('# ==========================================\n')

print(f'Toplam evrak: {len(se_list)}')
print(f'Sadece 5/1 konserve üreten evrak: {len(sadece_5_1_evraklar)}')
print(f'Filtreleme dışı kalan (yan ürünlü) evrak: {len(se_list) - len(sadece_5_1_evraklar)}')
print()

print('## SADECE 5/1 KONSERVE ÜRETİLEN EVRAKLAR')
print('| Tarih | Evrak No | Sapsız Vişne (kg) | MMV 0001-1 (adet) | MMV 0007 (adet) | Toplam 5/1 | Randıman (kg/adet) |')
print('|---|---|---:|---:|---:|---:|---:|')

total_raw = 0.0
total_konserve = 0.0
total_mm1 = 0.0
total_mm7 = 0.0
evrak_data = []
for s in se_list:
    if s['name'] not in sadece_5_1_evraklar:
        continue
    raw = raw_by_evrak[s['name']]
    kon_total = konserve_by_evrak[s['name']]
    mm1 = 0.0
    mm7 = 0.0
    for code, _, qty, _ in all_output_by_evrak[s['name']]:
        if code == 'MMV 0001-1':
            mm1 += qty
        elif code == 'MMV 0007':
            mm7 += qty
    rand = (raw / kon_total) if kon_total else 0
    total_raw += raw
    total_konserve += kon_total
    total_mm1 += mm1
    total_mm7 += mm7
    evrak_data.append((s['posting_date'], s['name'], raw, mm1, mm7, kon_total, rand))
    print(f"| {s['posting_date']} | {s['name']} | {raw:.2f} | {mm1:.2f} | {mm7:.2f} | {kon_total:.2f} | {rand:.4f} |")

print('\n## Genel 5/1 Konserve Randıman (Sadece 5/1 evraklar)')
print(f'- Üretilen evrak: {len(sadece_5_1_evraklar)}')
print(f'- Toplam sapsız vişne: **{total_raw:.2f} kg**')
print(f'- MMV 0001-1 toplam: {total_mm1:.2f} adet')
print(f'- MMV 0007 toplam: {total_mm7:.2f} adet')
print(f'- **Toplam 5/1 konserve: {total_konserve:.2f} adet**')
if total_konserve:
    print(f'- **Randıman: {total_raw / total_konserve:.4f} kg/adet**')

# Ek: tüm evraklarda (yan ürünlü dahil) sadece 5/1 oranı
print('\n## Karşılaştırma')
print('| Yöntem | Sapsız Vişne (kg) | 5/1 Konserve (adet) | Randıman (kg/adet) |')
print('|---|---:|---:|---:|')
print(f"| Sadece 5/1 evraklar | {total_raw:.2f} | {total_konserve:.2f} | {(total_raw / total_konserve):.4f} |")
all_raw = sum(raw_by_evrak[s['name']] for s in se_list)
all_kon = sum(konserve_by_evrak[s['name']] for s in se_list)
print(f"| Tüm evraklar (yan ürün dahil) | {all_raw:.2f} | {all_kon:.2f} | {(all_raw / all_kon):.4f} |")
