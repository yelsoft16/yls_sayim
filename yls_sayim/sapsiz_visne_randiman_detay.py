import frappe
from collections import defaultdict

# Sapsız vişne hammadde kodu
raw_code = 'HMV 0002'

# Vişne üretim belgeleri
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date, se.owner
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE s_warehouse IS NOT NULL AND item_code = %(raw)s
      )
    ORDER BY se.posting_date, se.creation
""", {"raw": raw_code}, as_dict=True)

print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Adet | Birim |')
print('|---|---|---|---|---:|---|')

raw_by_evrak = defaultdict(float)
out_by_evrak = defaultdict(float)
by_product = defaultdict(float)
total_raw = 0.0
total_out = 0.0

for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom, s_warehouse, t_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)

    raw_total = 0.0
    out_total = 0.0
    out_details = []
    for r in items:
        if r['item_code'] == raw_code and r['s_warehouse']:
            raw_total += float(r['qty'] or 0)
        if r['t_warehouse']:
            qty = float(r['qty'] or 0)
            out_total += qty
            out_details.append((r['item_code'], r['item_name'], qty, r['uom'] or ''))

    raw_by_evrak[s['name']] = raw_total
    out_by_evrak[s['name']] = out_total
    total_raw += raw_total
    total_out += out_total

    for code, name, qty, uom in out_details:
        by_product[(s['posting_date'], code, name, uom)] += qty
        print(f"| {s['posting_date']} | {s['name']} | {code} | {name} | {qty:.2f} | {uom} |")

print('\n## Evrak başına randıman (kg vişne / adet 5/1)')
print('| Tarih | Evrak No | Sapsız Vişne (kg) | Çıkan Ürün (adet) | Randıman (kg/adet) |')
print('|---|---|---:|---:|---:|')
for s in se_list:
    raw = raw_by_evrak.get(s['name'], 0.0)
    out = out_by_evrak.get(s['name'], 0.0)
    rand = (raw / out) if out else 0
    print(f"| {s['posting_date']} | {s['name']} | {raw:.2f} | {out:.2f} | {rand:.4f} |")

print('\n## Günlük randıman özeti')
print('| Tarih | Sapsız Vişne (kg) | Toplam Çıktı (adet) | Randıman |')
print('|---|---:|---:|---:|')
day_raw = defaultdict(float)
day_out = defaultdict(float)
for s in se_list:
    day_raw[s['posting_date']] += raw_by_evrak.get(s['name'], 0.0)
    day_out[s['posting_date']] += out_by_evrak.get(s['name'], 0.0)
for t in sorted(day_raw.keys()):
    r = day_raw[t]
    o = day_out[t]
    rand = r / o if o else 0
    print(f"| {t} | {r:.2f} | {o:.2f} | {rand:.4f} |")

print('\n## Çıkan ürünler toplamı')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam |')
print('|---|---|---|---:|')
prod_totals = defaultdict(float)
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom
        FROM `tabStock Entry Detail`
        WHERE parent = %s AND t_warehouse IS NOT NULL
    """, (s['name'],), as_dict=True)
    for r in items:
        prod_totals[(r['item_code'], r['item_name'], r['uom'] or '')] += float(r['qty'] or 0)

for (code, name, uom), qty in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f'| {code} | {name} | {uom} | {qty:.2f} |')

print(f'\n## Genel')
print(f'- Toplam sapsız vişne: {total_raw:.2f} kg')
print(f'- Toplam çıktı: {total_out:.2f} adet')
if total_out:
    print(f'- **Genel randıman: {total_raw / total_out:.4f} kg/adet**')
