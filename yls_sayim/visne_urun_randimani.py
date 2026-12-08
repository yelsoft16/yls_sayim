import frappe
from collections import defaultdict

raw_code = 'HMV 0002'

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
out_by_evrak = defaultdict(list)
total_raw = 0.0
total_out = 0.0

for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)

    raw_total = 0.0
    for r in items:
        if r['item_code'] == raw_code and r['s_warehouse']:
            raw_total += float(r['qty'] or 0)

    raw_by_evrak[s['name']] = raw_total
    total_raw += raw_total

    for r in items:
        if r['t_warehouse']:
            qty = float(r['qty'] or 0)
            out_by_evrak[s['name']].append((r['item_code'], r['item_name'], qty, r['uom'] or ''))
            total_out += qty

# Her ürün için randıman: toplam hammadde / toplam ürün
# Ancak: bir evrakta 1 kg vişne ile birden fazla ürün çıkarıldıysa, dağıtım yapılmalı
# Burada iki yöntem gösterilecek:
# 1) Brüt randıman: toplam hammadde / toplam ürün (yanıltıcı olabilir)
# 2) Orantılı randıman: evraktaki her ürünün miktarına göre vişne dağıtımı

# Yöntem 2: Her evraktaki toplam çıktı miktarına göre orantılı dağıtım
product_brut = defaultdict(float)
product_agirlikli = defaultdict(float)

for s in se_list:
    raw = raw_by_evrak.get(s['name'], 0.0)
    outputs = out_by_evrak.get(s['name'], [])
    if not outputs:
        continue
    total_out_evrak = sum(qty for _, _, qty, _ in outputs)
    for code, name, qty, uom in outputs:
        product_brut[(code, name, uom)] += qty
        if total_out_evrak > 0:
            pay = raw * (qty / total_out_evrak)
            product_agirlikli[(code, name, uom)] += pay

print('# ==========================================')
print('# ÜRÜNE ÖZEL RANDIMAN HESABI (Sapsız Vişne Hammaddesi)')
print('# ==========================================')
print()
print('Yöntem 2: Orantılı dağıtım — her evraktaki çıktı miktarına göre vişne dağıtılır.')
print()

print('| Ürün Kodu | Ürün Adı | Birim | Üretim (toplam) | Tahsis Edilen Vişne (kg) | Randıman (kg/birim) |')
print('|---|---|---|---:|---:|---:|')
for (code, name, uom) in sorted(product_brut.keys(), key=lambda x: -product_brut[x]):
    out = product_brut[(code, name, uom)]
    allocated = product_agirlikli[(code, name, uom)]
    if out > 0:
        rand = allocated / out
    else:
        rand = 0
    print(f"| {code} | {name} | {uom} | {out:.2f} | {allocated:.2f} | {rand:.4f} |")

print(f'\n## Özet')
print(f'- Toplam sapsız vişne: {total_raw:.2f} kg')
print(f'- Toplam çıktı (brüt): {total_out:.2f} (farklı birimler)')
print(f'- Ürün sayısı: {len(product_brut)}')
