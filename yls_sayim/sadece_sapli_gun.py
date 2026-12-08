import frappe
from collections import defaultdict

raw_sapli = 'HMV 0001'  # VİŞNE (saplı)
raw_sapsiz = 'HMV 0002'  # SAPSIZ VİŞNE
konserve_5_1 = 'MMV 0001-1'  # VİŞNE KONSERVESİ 5/1 Kg TNK

# 5/1 konservesi üreten tüm evraklar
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

# Her evrakta ne kadar sapsız ve saplı kullanıldığını bul
evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)

    sapli = 0.0
    sapsiz = 0.0
    kutu = 0.0
    for it in items:
        if it['s_warehouse']:
            if it['item_code'] == raw_sapli:
                sapli += float(it['qty'] or 0)
            elif it['item_code'] == raw_sapsiz:
                sapsiz += float(it['qty'] or 0)
        if it['t_warehouse'] and it['item_code'] == konserve_5_1:
            kutu += float(it['qty'] or 0)

    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'sapli': sapli,
        'sapsiz': sapsiz,
        'kutu': kutu
    })

# Tüm evrakları göster
print('## TÜM 5/1 KONSERVE ÜRETİM EVRAKLARI')
print('| Tarih | Evrak No | Saplı (kg) | Sapsız (kg) | Toplam Hammadde | 5/1 Kutu |')
print('|---|---|---:|---:|---:|---:|')
for d in evrak_data:
    print(f"| {d['tarih']} | {d['evrak']} | {d['sapli']:.2f} | {d['sapsiz']:.2f} | {d['sapli'] + d['sapsiz']:.2f} | {d['kutu']:.0f} |")

# Sadece saplı kullanılan (sapsız = 0) evraklar
print('\n## SADECE SAPLI KULLANILAN EVRAKLAR (sapsız = 0)')
print('| Tarih | Evrak No | Saplı (kg) | 5/1 Kutu |')
print('|---|---|---:|---:|')
sadece_sapli = [d for d in evrak_data if d['sapsiz'] == 0 and d['sapli'] > 0]
for d in sadece_sapli:
    print(f"| {d['tarih']} | {d['evrak']} | {d['sapli']:.2f} | {d['kutu']:.0f} |")

print(f'\n- Sadece saplı kullanılan evrak sayısı: **{len(sadece_sapli)}**')

# Sadece sapsız kullanılan (sapli = 0)
print('\n## SADECE SAPSIZ KULLANILAN EVRAKLAR (sapli = 0)')
print('| Tarih | Evrak No | Sapsız (kg) | 5/1 Kutu |')
print('|---|---|---:|---:|')
sadece_sapsiz = [d for d in evrak_data if d['sapli'] == 0 and d['sapsiz'] > 0]
for d in sadece_sapsiz:
    print(f"| {d['tarih']} | {d['evrak']} | {d['sapsiz']:.2f} | {d['kutu']:.0f} |")

print(f'\n- Sadece sapsız kullanılan evrak sayısı: **{len(sadece_sapsiz)}**')

# Karışık (hem saplı hem sapsız)
print('\n## KARIŞIK KULLANILAN EVRAKLAR (sapli + sapsiz)')
print('| Tarih | Evrak No | Saplı (kg) | Sapsız (kg) | 5/1 Kutu |')
print('|---|---|---:|---:|---:|')
karisik = [d for d in evrak_data if d['sapli'] > 0 and d['sapsiz'] > 0]
for d in karisik:
    print(f"| {d['tarih']} | {d['evrak']} | {d['sapli']:.2f} | {d['sapsiz']:.2f} | {d['kutu']:.0f} |")

print(f'\n- Karışık kullanılan evrak sayısı: **{len(karisik)}**')

# Toplam
total_sapli = sum(d['sapli'] for d in evrak_data)
total_sapsiz = sum(d['sapsiz'] for d in evrak_data)
total_kutu = sum(d['kutu'] for d in evrak_data)
print(f'\n## GENEL TOPLAM')
print(f'- Toplam saplı kullanım: {total_sapli:.2f} kg')
print(f'- Toplam sapsız kullanım: {total_sapsiz:.2f} kg')
print(f'- Toplam 5/1 kutu: {total_kutu:.0f}')
