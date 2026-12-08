import frappe
from collections import defaultdict

furikon = 'MMV 0007'

# FURİKON üretim evrakları
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code = %s
      )
    ORDER BY se.posting_date
""", (furikon,), as_dict=True)

print(f'## FURİKON ÜRETİM EVRAKLARI: {len(se_list)}')

# Her evraktaki KULLANILAN hammaddeleri topla
hammadde_totals = defaultdict(float)
hammadde_names = {}
hammadde_uom = {}

evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)
    
    furikon_out = 0.0
    evrak_hammaddeler = []
    for it in items:
        if it['t_warehouse'] and it['item_code'] == furikon:
            furikon_out += float(it['qty'] or 0)
        if it['s_warehouse']:
            code = it['item_code']
            qty = float(it['qty'] or 0)
            hammadde_totals[code] += qty
            hammadde_names[code] = it['item_name']
            hammadde_uom[code] = it['uom'] or ''
            evrak_hammaddeler.append((code, it['item_name'], qty, it['uom'] or ''))
    
    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'furikon': furikon_out,
        'hammaddeler': evrak_hammaddeler
    })

# Her evraktaki hammaddeleri göster
print('\n## EVRAK BAZINDA DETAY')
for d in evrak_data:
    print(f'\n### {d["evrak"]} - {d["tarih"]} (FURİKON: {d["furikon"]:.0f} kutu)')
    print('| Ürün Kodu | Ürün Adı | Miktar | Birim |')
    print('|---|---|---:|---|')
    for code, name, qty, uom in d['hammaddeler']:
        print(f"| {code} | {name} | {qty:.2f} | {uom} |")

# Toplam hammaddeler
print('\n## TÜM EVRAKLARDA KULLANILAN TOPLAM HAMMADDE')
print('| Ürün Kodu | Ürün Adı | Toplam Miktar | Birim |')
print('|---|---|---:|---|')
total_furikon = sum(d['furikon'] for d in evrak_data)
for code, total in sorted(hammadde_totals.items(), key=lambda x: -x[1]):
    name = hammadde_names.get(code, code)
    uom = hammadde_uom.get(code, '')
    print(f"| {code} | {name} | {total:.2f} | {uom} |")

print(f'\n- **Toplam FURİKON üretimi:** {total_furikon:.0f} kutu')

# 1 kutu başına kullanım
print(f'\n## 1 KUTU BAŞINA HAMMADDE KULLANIMI')
print('| Ürün Kodu | Ürün Adı | Birim | Miktar / 1 Kutu |')
print('|---|---|---|---:|')
for code, total in sorted(hammadde_totals.items(), key=lambda x: -x[1]):
    name = hammadde_names.get(code, code)
    uom = hammadde_uom.get(code, '')
    per_kutu = total / total_furikon if total_furikon else 0
    print(f"| {code} | {name} | {uom} | {per_kutu:.4f} |")
