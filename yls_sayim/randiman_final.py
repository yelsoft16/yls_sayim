import frappe
from collections import defaultdict

raw_code = 'HMV 0002'  # sapsız vişne
konserve_5_1 = 'MMV 0001-1'  # VİŞNE KONSERVESİ 5/1 Kg TNK
konserve_1_1 = 'MMV 0004'  # VİŞNE KONSERVESİ 1/1 Kg TNK

# 5/1 + 1/1 üretim evraklarını çek
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code IN (%s, %s)
      )
    ORDER BY se.posting_date
""", (konserve_5_1, konserve_1_1), as_dict=True)

print(f'## 5/1 + 1/1 KONSERVE ÜRETEN EVRAKLAR: {len(se_list)}')

# Her evrakta:
# 1) Konserve ürünleri (5/1 + 1/1) toplam adet
# 2) Sapsız vişne girdisi
evrak_data = {}
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)

    konserve_toplam = 0.0  # 5/1 + 1/1 toplam
    sapsiz = 0.0
    for it in items:
        if it['t_warehouse'] and it['item_code'] in (konserve_5_1, konserve_1_1):
            konserve_toplam += float(it['qty'] or 0)
        if it['s_warehouse'] and it['item_code'] == raw_code:
            sapsiz += float(it['qty'] or 0)

    if sapsiz > 0 and konserve_toplam > 0:
        evrak_data[s['name']] = {
            'tarih': s['posting_date'],
            'sapsiz': sapsiz,
            'konserve': konserve_toplam,
            'konserve_5_1': sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == konserve_5_1),
            'konserve_1_1': sum(float(it['qty'] or 0) for it in items if it['t_warehouse'] and it['item_code'] == konserve_1_1)
        }

print('\n## EVRAK BAZINDA DETAY')
print('| Tarih | Evrak No | Sapsız Vişne | 5/1 Kutu | 1/1 Kutu | Toplam Konserve |')
print('|---|---|---:|---:|---:|---:|')
total_sapsiz = 0.0
total_5_1 = 0.0
total_1_1 = 0.0
for evrak, d in evrak_data.items():
    print(f"| {d['tarih']} | {evrak} | {d['sapsiz']:.2f} | {d['konserve_5_1']:.0f} | {d['konserve_1_1']:.0f} | {d['konserve']:.0f} |")
    total_sapsiz += d['sapsiz']
    total_5_1 += d['konserve_5_1']
    total_1_1 += d['konserve_1_1']

print(f"| **TOPLAM** | - | **{total_sapsiz:.2f}** | **{total_5_1:.0f}** | **{total_1_1:.0f}** | **{total_5_1 + total_1_1:.0f}** |")

# 5/1 Randımanı: sadece 5/1 kutular için
total_konserve = total_5_1 + total_1_1
print(f'\n## ===========================================')
print('## 5/1 KONSERVE RANDIMANI (DÜZELTİLMİŞ)')
print('## ===========================================\n')

print(f'### Yöntem A: Sadece 5/1 kutu sayısı')
print(f'   - 5/1 kutu: {total_5_1:.0f}')
print(f'   - 5/1 + 1/1 için toplam sapsız vişne: {total_sapsiz:.2f} kg')
if total_5_1 > 0:
    # Orantılı pay: 5/1'in konserve içindeki payı
    if total_konserve > 0:
        ratio_5_1 = total_5_1 / total_konserve
        sapsiz_5_1 = total_sapsiz * ratio_5_1
        print(f'   - 5/1\'in toplam konservedeki payı: {ratio_5_1:.4f}')
        print(f'   - 5/1\'e düşen sapsız vişne: {sapsiz_5_1:.2f} kg')
        rand = sapsiz_5_1 / total_5_1
        print(f'   - **Randıman: {rand:.4f} kg/adet**')

# Yöntem B: 5/1 + 1/1 toplam konserve (sapsız vişne toplamı)
print(f'\n### Yöntem B: Tüm konserve (5/1 + 1/1) birleşik randıman')
if total_konserve > 0:
    rand = total_sapsiz / total_konserve
    print(f'   - 5/1 kutu: {total_5_1:.0f}')
    print(f'   - 1/1 kutu: {total_1_1:.0f}')
    print(f'   - Toplam konserve kutu: {total_konserve:.0f}')
    print(f'   - Toplam sapsız vişne: {total_sapsiz:.2f} kg')
    print(f'   - **Birleşik randıman: {rand:.4f} kg/adet**')

# 1/1 Randımanı (Senin sorun)
print(f'\n## ===========================================')
print('## 1/1 KONSERVE RANDIMANI (Senin özellikle istediğin)')
print('## ===========================================\n')

if total_1_1 > 0:
    ratio_1_1 = total_1_1 / total_konserve
    sapsiz_1_1 = total_sapsiz * ratio_1_1
    rand_1_1 = sapsiz_1_1 / total_1_1
    print(f'- 1/1 kutu: {total_1_1:.0f}')
    print(f'- 1/1\'e düşen sapsız vişne: {sapsiz_1_1:.2f} kg')
    print(f'- **Randıman: {rand_1_1:.4f} kg/adet**')
