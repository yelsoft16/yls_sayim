import frappe
from collections import defaultdict

furikon = 'MMV 0007'
sapli = 'HMV 0001'
sapsiz = 'HMV 0002'
boy2 = 'YMV 0002'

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
print()

# Her evrakta saplı/sapsız/2.boy miktarları
evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)
    
    sapli_q = 0.0
    sapsiz_q = 0.0
    boy2_q = 0.0
    furikon_out = 0.0
    
    for it in items:
        if it['s_warehouse']:
            if it['item_code'] == sapli:
                sapli_q += float(it['qty'] or 0)
            elif it['item_code'] == sapsiz:
                sapsiz_q += float(it['qty'] or 0)
            elif it['item_code'] == boy2:
                boy2_q += float(it['qty'] or 0)
        if it['t_warehouse'] and it['item_code'] == furikon:
            furikon_out += float(it['qty'] or 0)
    
    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'sapli': sapli_q,
        'sapsiz': sapsiz_q,
        'boy2': boy2_q,
        'furikon': furikon_out
    })

# Evrak bazında tablo
print('## EVRAK BAZINDA VİŞNE KULLANIMI')
print('| Tarih | Evrak No | Saplı (kg) | Sapsız (kg) | 2. Boy (kg) | Toplam Vişne | FURİKON |')
print('|---|---|---:|---:|---:|---:|---:|')
for d in evrak_data:
    toplam_visne = d['sapli'] + d['sapsiz'] + d['boy2']
    print(f"| {d['tarih']} | {d['evrak']} | {d['sapli']:.2f} | {d['sapsiz']:.2f} | {d['boy2']:.2f} | {toplam_visne:.2f} | {d['furikon']:.0f} |")

# Toplam
total_sapli = sum(d['sapli'] for d in evrak_data)
total_sapsiz = sum(d['sapsiz'] for d in evrak_data)
total_boy2 = sum(d['boy2'] for d in evrak_data)
total_visne = total_sapli + total_sapsiz + total_boy2
total_furikon = sum(d['furikon'] for d in evrak_data)

print(f"\n## TOPLAM")
print(f"- Toplam saplı kullanım: {total_sapli:.2f} kg")
print(f"- Toplam sapsız kullanım: {total_sapsiz:.2f} kg")
print(f"- Toplam 2. boy kullanım: {total_boy2:.2f} kg")
print(f"- **Toplam vişne kullanımı: {total_visne:.2f} kg**")
print(f"- Toplam FURİKON: {total_furikon:.0f} kutu")

# 1 kutu başına
print(f'\n## 1 KUTU FURİKON İÇİN VİŞNE KULLANIMI')
if total_furikon > 0:
    print(f'- Saplı: {total_sapli / total_furikon:.4f} kg/kutu')
    print(f'- Sapsız: {total_sapsiz / total_furikon:.4f} kg/kutu')
    print(f'- 2. boy: {total_boy2 / total_furikon:.4f} kg/kutu')
    print(f'- **Toplam vişne: {total_visne / total_furikon:.4f} kg/kutu**')
