import frappe
from collections import defaultdict

konserve_5_1 = 'MMV 0001-1'
furikon = 'MMV 0007'
boy2 = 'YMV 0002'
visne_surup = 'YMM 0001'
seker = 'YHM 0001'
fruktoz = 'YHM 0004'
visne_sapsiz = 'HMV 0002'

# 1) FURİKON üretim evrakları
print('## FURİKON ÜRETİM EVRAKLARI')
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
print(f'Evrak sayısı: {len(se_list)}')

# Her evraktaki kalemler
evrak_data = []
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (s['name'],), as_dict=True)
    print(f'\n### {s["name"]} - {s["posting_date"]}')
    print('| Yön | Ürün Kodu | Ürün Adı | Miktar |')
    print('|---|---|---|---:|')
    boy2_used = 0.0
    furikon_out = 0.0
    diger = {}
    for it in items:
        yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
        print(f"| {yon} | {it['item_code']} | {it['item_name']} | {float(it['qty']):.2f} |")
        if it['s_warehouse'] and it['item_code'] == boy2:
            boy2_used += float(it['qty'] or 0)
        if it['t_warehouse'] and it['item_code'] == furikon:
            furikon_out += float(it['qty'] or 0)
        if it['s_warehouse'] and it['item_code'] != boy2:
            diger[it['item_code']] = (it['item_name'], float(it['qty'] or 0))
    evrak_data.append({
        'evrak': s['name'],
        'tarih': s['posting_date'],
        'boy2': boy2_used,
        'furikon': furikon_out,
        'diger': diger
    })
    print(f'  → 2. boy: {boy2_used:.2f} kg, FURİKON: {furikon_out:.0f}')

# 2) Toplam
total_boy2 = sum(d['boy2'] for d in evrak_data)
total_furikon = sum(d['furikon'] for d in evrak_data)
print(f'\n## TOPLAM')
print(f'- Toplam 2. boy vişne: {total_boy2:.2f} kg')
print(f'- Toplam FURİKON: {total_furikon:.0f} kutu')
if total_furikon > 0:
    print(f'- **2. boy / FURİKON: {total_boy2 / total_furikon:.4f} kg/kutu**')

# 3) Faturalardan birim fiyatları bul
def fatura_ortalama(item_code):
    rows = frappe.db.sql("""
        SELECT c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
    """, (item_code,), as_dict=True)
    total_qty = sum(float(r['qty'] or 0) for r in rows)
    total_amount = sum(float(r['amount'] or 0) for r in rows)
    if total_qty:
        return (total_amount / total_qty), total_qty, total_amount, len(rows)
    return 0, 0, 0, 0

# 1 kg sapsız vişne = 110 TL (faturadan)
visne_unit = 110.00
seker_unit, _, _, _ = fatura_ortalama(seker)
fruktoz_unit, _, _, _ = fatura_ortalama(fruktoz)
kutu_unit, _, _, _ = fatura_ortalama('AMB 00069')  # FURİKON 5/1 kutu
kapak_unit, _, _, _ = fatura_ortalama('AMB 00075')  # 5/1 kapak (aynı kod)

# Şurup maliyeti
seker_per_kg_surup = 0.1281
fruktoz_per_kg_surup = 0.1581
surup_maliyet = (seker_per_kg_surup * seker_unit) + (fruktoz_per_kg_surup * fruktoz_unit)

# 2. boy vişne maliyeti: sapsız vişne ile aynı kabul edilebilir (110 TL/kg)
# çünkü 2. boy vişne sapsız vişneden üretiliyor (boylama fire'sinden)
boy2_unit = 110.00

# İşçilik
calisan_sayisi = 35
asgari_ucret = 30000
iscilik_toplam = calisan_sayisi * asgari_ucret
toplam_kutu_5_1 = 82247
toplam_kutu_1_1 = 1211
toplam_kutu_furikon = total_furikon
toplam_kutu_all = toplam_kutu_5_1 + toplam_kutu_1_1 + toplam_kutu_furikon
iscilik_per_kutu = iscilik_toplam / toplam_kutu_all

# Nakliye (sadece vişne nakliye - FURİKON'da nakliye yok çünkü kendi içinde 2. boy var)
# Ama 2. boy vişne üretilirken sapsız vişne nakliyesi zaten 5/1 üretiminde hesaplandı
# FURİKON'da ayrıca nakliye hesaplamayalım, sadece direkt maliyet

print(f'\n## BİRİM FİYATLAR')
print(f'- Sapsız vişne (HMV 0002): {visne_unit:.4f} TL/kg')
print(f'- Şeker: {seker_unit:.4f} TL/kg')
print(f'- Fruktoz: {fruktoz_unit:.4f} TL/kg')
print(f'- Teneke kutu (FURİKON 5/1, AMB 00069): {kutu_unit:.4f} TL/adet')
print(f'- Teneke kapak (5/1, AMB 00075): {kapak_unit:.4f} TL/adet')
print(f'- Şurup maliyeti: {surup_maliyet:.4f} TL/kg')

# 4) Birim başına maliyet (1 kutu)
print(f'\n## 1 ADET FURİKON 5/1 KG TNK MALİYETİ')
print('| Satır | Kalem | Miktar | Birim | Birim Fiyat | Tutar (TL) |')
print('|---|---|---:|---|---:|---:|')

direkt_toplam = 0.0

# 1) 2. boy vişne
boy2_cost = (total_boy2 / total_furikon) * boy2_unit
print(f"| 1 | 2. BOY VİŞNE (YMV 0002) | {total_boy2 / total_furikon:.4f} | kg | {boy2_unit:.4f} | {boy2_cost:.4f} |")
direkt_toplam += boy2_cost

# 2) Teneke kutu 5/1 (FURİKON)
print(f"| 2 | TENEKE KUTU 5/1 (AMB 00069) | 1 | ADET | {kutu_unit:.4f} | {kutu_unit:.4f} |")
direkt_toplam += kutu_unit

# 3) Teneke kapak
print(f"| 3 | TENEKE KAPAK 5/1 (AMB 00075) | 1 | ADET | {kapak_unit:.4f} | {kapak_unit:.4f} |")
direkt_toplam += kapak_unit

# 4) İşçilik
print(f"| 4 | İŞÇİLİK (paylaşım) | - | - | {iscilik_per_kutu:.4f} | {iscilik_per_kutu:.4f} |")
direkt_toplam += iscilik_per_kutu

# 5) Doğalgaz+Elektrik
print(f"| 5 | DOĞALGAZ + ELEKTRİK | - | - | - | 0,00 |")

# 6) Genel gider %20
genel_gider = direkt_toplam * 0.20
print(f"| 6 | GENEL GİDER (%20) | - | - | - | {genel_gider:.4f} |")

toplam = direkt_toplam + genel_gider
print(f"| **TOPLAM** | - | - | - | - | **{toplam:.4f}** |")
