import frappe
from collections import defaultdict

raw_code = 'HMV 0002'  # sapsız vişne
konserve_5_1 = 'MMV 0001-1'  # VİŞNE KONSERVESİ 5/1 Kg TNK

# Tüm 5/1 konserve üretim evraklarını çek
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
""", (konserve_5_1,), as_dict=True)

print(f'## 5/1 KONSERVE ÜRETEN EVRAKLAR: {len(se_list)}')

# Her evrakta:
# 1) Hangi ürünler üretildi (t_warehouse olan)
# 2) Sapsız vişne kullanımı (s_warehouse olan)
evrak_data = {}
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)

    produced = []  # t_warehouse olanlar (çıktı)
    consumed = []  # s_warehouse olanlar (girdi)
    for it in items:
        if it['t_warehouse']:
            produced.append((it['item_code'], it['item_name'], float(it['qty'] or 0)))
        if it['s_warehouse']:
            consumed.append((it['item_code'], it['item_name'], float(it['qty'] or 0)))

    evrak_data[s['name']] = {
        'tarih': s['posting_date'],
        'produced': produced,
        'consumed': consumed
    }

# Her evraktaki ürün çeşidi sayısı
print('\n## EVRAK DETAYLARI')
print('| Tarih | Evrak No | Üretilen Ürünler | Sapsız Vişne (kg) | 5/1 Kutu | Ürün Çeşidi |')
print('|---|---|---|---:|---:|---|')

raw_by_evrak = {}
kutu_by_evrak = {}
prod_count_by_evrak = {}
for evrak, data in evrak_data.items():
    prod_list = ', '.join([f"{n} ({q:.0f})" for c, n, q in data['produced']])
    raw = sum(q for c, n, q in data['consumed'] if c == raw_code)
    kutu = sum(q for c, n, q in data['produced'] if c == konserve_5_1)
    n_unique = len(set(c for c, n, q in data['produced']))
    print(f"| {data['tarih']} | {evrak} | {prod_list} | {raw:.2f} | {kutu:.0f} | {n_unique} |")
    raw_by_evrak[evrak] = raw
    kutu_by_evrak[evrak] = kutu
    prod_count_by_evrak[evrak] = n_unique

# Yöntem 1: SADECE 5/1 KONSERVE ÜRETEN EVRAKLAR (yan ürün yok, sadece 5/1 çıktısı var)
print('\n\n## ===========================================')
print('## YÖNTEM 1: SADECE 5/1 KONSERVE ÜRETEN EVRAKLAR')
print('## (Sadece 1 tane ürün çıktısı olan evraklar)')
print('## ===========================================\n')

sadece_5_1_evraklar = {e: d for e, d in evrak_data.items() if prod_count_by_evrak[e] == 1}
sadece_5_1_raw = sum(raw_by_evrak[e] for e in sadece_5_1_evraklar)
sadece_5_1_kutu = sum(kutu_by_evrak[e] for e in sadece_5_1_evraklar)
print(f'- Evrak sayısı: {len(sadece_5_1_evraklar)}')
print(f'- Toplam sapsız vişne: {sadece_5_1_raw:.2f} kg')
print(f'- Toplam 5/1 kutu: {sadece_5_1_kutu:.0f}')
if sadece_5_1_kutu > 0:
    rand_sadece_5_1 = sadece_5_1_raw / sadece_5_1_kutu
    print(f'- **Randıman: {rand_sadece_5_1:.4f} kg/adet**')

# Yöntem 2: ORANTILI DAĞITIM (her evraktaki tüm sapsız vişne, tüm ürünlere oranlı)
print('\n\n## ===========================================')
print('## YÖNTEM 2: ORANTILI DAĞITIM (her ürüne payı)')
print('## ===========================================\n')

# Her evrakta toplam ürün (kg/adet toplamı), sapsız vişne / toplam çıktı = 1 kutu başına
total_5_1_kutu_orantili = 0.0
total_5_1_raw_pay = 0.0
for evrak, data in evrak_data.items():
    raw = raw_by_evrak[evrak]
    kutu = kutu_by_evrak[evrak]
    # Bu evraktaki toplam çıktı (kg/adet toplamı, basit oran)
    total_out = sum(q for c, n, q in data['produced'])
    if kutu > 0 and total_out > 0:
        # 5/1'in payı
        ratio = kutu / total_out
        raw_pay = raw * ratio
        total_5_1_kutu_orantili += kutu
        total_5_1_raw_pay += raw_pay

print(f'- Toplam 5/1 kutu: {total_5_1_kutu_orantili:.0f}')
print(f'- Orantılı dağıtımla 5/1\'e düşen sapsız vişne: {total_5_1_raw_pay:.2f} kg')
if total_5_1_kutu_orantili > 0:
    rand_orantili = total_5_1_raw_pay / total_5_1_kutu_orantili
    print(f'- **Randıman: {rand_orantili:.4f} kg/adet**')

# Yöntem 3: TÜM EVRAKLARDAKİ TÜM SAPSIZ VİŞNEYİ 5/1'E SAY (kaba hesap)
print('\n\n## ===========================================')
print('## YÖNTEM 3: TÜM SAPSIZ VİŞNE 5/1\'E SAY (kaba)')
print('## ===========================================\n')

# Tüm 5/1 üreten evraklardaki tüm sapsız vişne
total_raw_all = sum(raw_by_evrak.values())
total_kutu_all = sum(kutu_by_evrak.values())
print(f'- Tüm evraklardaki sapsız vişne: {total_raw_all:.2f} kg')
print(f'- Tüm 5/1 kutu: {total_kutu_all:.0f}')
if total_kutu_all > 0:
    rand_kaba = total_raw_all / total_kutu_all
    print(f'- **Randıman: {rand_kaba:.4f} kg/adet**')

# Özet
print('\n\n## ===========================================')
print('## ÖZET')
print('## ===========================================')
print('| Yöntem | Sapsız Vişne (kg) | 5/1 Kutu | Randıman (kg/adet) |')
print('|---|---:|---:|---:|')
if sadece_5_1_kutu > 0:
    print(f"| Sadece 5/1 üreten evraklar | {sadece_5_1_raw:.2f} | {sadece_5_1_kutu:.0f} | {sadece_5_1_raw / sadece_5_1_kutu:.4f} |")
if total_5_1_kutu_orantili > 0:
    print(f"| Orantılı dağıtım | {total_5_1_raw_pay:.2f} | {total_5_1_kutu_orantili:.0f} | {total_5_1_raw_pay / total_5_1_kutu_orantili:.4f} |")
if total_kutu_all > 0:
    print(f"| Kaba (tüm sapsız vişne) | {total_raw_all:.2f} | {total_kutu_all:.0f} | {total_raw_all / total_kutu_all:.4f} |")

print(f'\n**Beklentin: < 4,25 kg/adet**')
