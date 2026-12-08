import frappe
from collections import defaultdict

raw_code = 'HMV 0002'
konserve_codes = ('MMV 0001-1', 'MMV 0007', 'MMV 0004', 'MMV 0001')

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

print('# ==========================================')
print('# 5/1 KONSERVE BİRLEŞİK RANDIMAN (MMV 0001-1 + MMV 0007 + MMV 0004 + MMV 0001)')
print('# ==========================================\n')

raw_by_evrak = defaultdict(float)
konserve_by_evrak = defaultdict(float)
all_output_by_evrak = defaultdict(list)

total_raw = 0.0
total_konserve = 0.0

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
    for r in items:
        if r['item_code'] == raw_code and r['s_warehouse']:
            raw += float(r['qty'] or 0)
        if r['t_warehouse']:
            qty = float(r['qty'] or 0)
            all_out.append((r['item_code'], r['item_name'], qty, r['uom'] or ''))
            if r['item_code'] in konserve_codes:
                konserve += qty

    raw_by_evrak[s['name']] = raw
    konserve_by_evrak[s['name']] = konserve
    all_output_by_evrak[s['name']] = all_out
    total_raw += raw
    total_konserve += konserve

print('## Evrak bazında (sadece 5/1 konserve dikkate alınarak)')
print('| Tarih | Evrak No | Sapsız Vişne (kg) | 5/1 Konserve (adet) | Randıman (kg/adet) |')
print('|---|---|---:|---:|---:|')
for s in se_list:
    raw = raw_by_evrak.get(s['name'], 0.0)
    kon = konserve_by_evrak.get(s['name'], 0.0)
    rand = (raw / kon) if kon else 0
    print(f"| {s['posting_date']} | {s['name']} | {raw:.2f} | {kon:.2f} | {rand:.4f} |")

print('\n## 5/1 Konserve ürün kırılımı (evrak başına)')
print('| Tarih | Evrak No | Ürün Kodu | Adet |')
print('|---|---|---|---:|')
for s in se_list:
    for code, name, qty, uom in all_output_by_evrak.get(s['name'], []):
        if code in konserve_codes:
            print(f"| {s['posting_date']} | {s['name']} | {code} ({name}) | {qty:.2f} |")

print('\n## Ürün bazında toplam')
print('| Ürün Kodu | Ürün Adı | Adet |')
print('|---|---|---:|')
prod_totals = defaultdict(float)
prod_names = {}
for s in se_list:
    for code, name, qty, uom in all_output_by_evrak.get(s['name'], []):
        if code in konserve_codes:
            prod_totals[code] += qty
            prod_names[code] = name
for code in konserve_codes:
    if code in prod_totals:
        print(f"| {code} | {prod_names[code]} | {prod_totals[code]:.2f} |")

print('\n## Genel 5/1 Konserve Birleşik Randıman')
print(f'- Toplam sapsız vişne: **{total_raw:.2f} kg**')
print(f'- Toplam 5/1 konserve (MMV 0001-1 + MMV 0007 + MMV 0004 + MMV 0001): **{total_konserve:.2f} adet**')
if total_konserve:
    print(f'- **Birleşik randıman: {total_raw / total_konserve:.4f} kg/adet**')

print('\n## Yöntem Açıklaması')
print('- Tüm evraklardaki sapsız vişne (HMV 0002) miktarı toplandı')
print('- Tüm evraklardaki 5/1 konserve ürünleri toplandı (yan ürünler hariç)')
print('- Randıman = toplam vişne / toplam 5/1 kutu')
print('  (Bu yöntemde 1 evrakta hem 5/1 hem de püre/su çıkıyorsa, tüm vişne 5/1 kutusuna sayılır)')
