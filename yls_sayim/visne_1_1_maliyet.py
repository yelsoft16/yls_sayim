import frappe

# 1/1 konserve üretim evrağı
evrak = 'MAT-STE-2026-00217'

# Üretim detayları
items = frappe.db.sql("""
    SELECT item_code, item_name, qty, uom, t_warehouse, s_warehouse
    FROM `tabStock Entry Detail`
    WHERE parent = %s
    ORDER BY idx
""", (evrak,), as_dict=True)

print(f'## {evrak} - VİŞNE KONSERVESİ 1/1 Kg TNK MALİYETİ')
print('| Ürün Kodu | Ürün Adı | Miktar | Birim | Yön |')
print('|---|---|---:|---|---|')
for it in items:
    yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
    print(f"| {it['item_code']} | {it['item_name']} | {float(it['qty']):.2f} | {it['uom'] or ''} | {yon} |")

# Üretim adedi
kutu = 1211

# Girdiler
visne_sapsiz = 973.02
surup = 326.00
kutu_1_1 = 1211
kapak_1_1 = 1211
karton_kutu_1_1 = 100.51
etiket_1_1 = 1211

print(f'\n## ÜRETİM BİLGİSİ')
print(f'- 1/1 kutu üretimi: {kutu}')

# Birim fiyatlar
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

# 1 kg sapsız vişne = 110 TL
visne_unit = 110.00
# Teneke kutu 1/1 (AMB 0013)
kutu_1_1_unit, kutu_1_1_qty, kutu_1_1_amount, kutu_1_1_count = fatura_ortalama('AMB 0013')
# Teneke kutu kapak 1/1 (AMB 0146)
kapak_1_1_unit, kapak_1_1_qty, kapak_1_1_amount, kapak_1_1_count = fatura_ortalama('AMB 0146')
# Etiket 1/1 (AMB 00123)
etiket_unit, etiket_qty, etiket_amount, etiket_count = fatura_ortalama('AMB 00123')
# Karton kutu 1/1 (AMB 0025)
karton_unit, karton_qty, karton_amount, karton_count = fatura_ortalama('AMB 0025')
# Vişne şurubu (YMM 0001)
surup_unit, surup_qty, surup_amount, surup_count = fatura_ortalama('YMM 0001')
# Şeker (YHM 0001)
seker_unit, seker_qty, seker_amount, seker_count = fatura_ortalama('YHM 0001')
# Fruktoz (YHM 0004)
fruktoz_unit, fruktoz_qty, fruktoz_amount, fruktoz_count = fatura_ortalama('YHM 0004')
# Sitrik asit (YRD 0004)
sitrik_unit, sitrik_qty, sitrik_amount, sitrik_count = fatura_ortalama('YRD 0004')

print(f'\n## BİRİM FİYATLAR (Fatura ortalamaları)')
print(f'- Sapsız vişne (HMV 0002): 110,0000 TL/kg')
print(f'- Teneke kutu 1/1 (AMB 0013): {kutu_1_1_unit:.4f} TL/adet ({kutu_1_1_count} fatura, {kutu_1_1_qty:.0f} adet)')
print(f'- Teneke kapak 1/1 (AMB 0146): {kapak_1_1_unit:.4f} TL/adet ({kapak_1_1_count} fatura, {kapak_1_1_qty:.0f} adet)')
print(f'- Etiket 1/1 (AMB 00123): {etiket_unit:.4f} TL/adet ({etiket_count} fatura)')
print(f'- Karton kutu 1/1 (AMB 0025): {karton_unit:.4f} TL/adet ({karton_count} fatura)')
print(f'- Vişne şurubu (YMM 0001): {surup_unit:.4f} TL/kg')

# Şurup maliyeti
print(f'\n## VİŞNE ŞURUBU MALİYETİ (1 kg şurup)')
print(f'- Şeker (0,1283 kg): {seker_unit:.4f} TL × 0,1283 = {seker_unit * 0.1283:.4f} TL')
print(f'- Fruktoz (0,1582 kg): {fruktoz_unit:.4f} TL × 0,1582 = {fruktoz_unit * 0.1582:.4f} TL')
print(f'- **1 kg şurup maliyeti: {(seker_unit * 0.1283) + (fruktoz_unit * 0.1582):.4f} TL**')

# Vişne nakliye (sadece bu evrak için değil, tüm üretimin paylaştırılması)
nakliye_total = 1070000.00  # Temmuz toplamı
toplam_kutu_5_1 = 82247  # 5/1 toplam
toplam_kutu_1_1 = kutu   # 1/1 toplam
# Nakliye paylaşımı: 5/1 toplam kutu / toplam kutu (5/1+1/1)
toplam_kutu_all = toplam_kutu_5_1 + toplam_kutu_1_1
nakliye_per_kutu_5_1 = nakliye_total / toplam_kutu_all * toplam_kutu_5_1 / toplam_kutu_5_1
nakliye_per_kutu_1_1 = nakliye_total / toplam_kutu_all
print(f'\n- Toplam vişne nakliye: {nakliye_total:.2f} TL')
print(f'- 1/1\'e düşen nakliye payı: {nakliye_per_kutu_1_1:.4f} TL/kutu')

# İşçilik
calisan_sayisi = 35
asgari_ucret = 30000
iscilik_toplam = calisan_sayisi * asgari_ucret
iscilik_per_kutu = iscilik_toplam / toplam_kutu_all
print(f'\n## İŞÇİLİK (35 kişi × {asgari_ucret} TL = {iscilik_toplam} TL)')
print(f'- Tüm üretime dağılım: {iscilik_per_kutu:.4f} TL/kutu')

# Genel gider
direkt_toplam = 0.0  # aşağıda hesaplanacak
genel_gider_per_kutu = 0.0
genel_toplam_per_kutu = 0.0

# Şimdi maliyet tablosu
print(f'\n## VİŞNE KONSERVE MALİYETİ - 1 Teneke Kutu 1/1 Kg (1 ADET)')
print('| Satır | Kalem | Miktar | Birim | Birim Fiyat | Tutar (TL) |')
print('|---|---|---:|---|---:|---:|')

# 1) Sapsız vişne
visne_cost = visne_sapsiz * visne_unit
print(f"| 1 | SAPSIZ VİŞNE (HMV 0002) | {visne_sapsiz:.2f} | kg | {visne_unit:.4f} | {visne_cost:.2f} |")
direkt_toplam += visne_cost

# 1b) Vişne nakliye (paylaşım)
print(f"| 1b | VİŞNE NAKLİYE (paylaşım) | - | - | {nakliye_per_kutu_1_1:.4f} | {nakliye_per_kutu_1_1:.2f} |")
direkt_toplam += nakliye_per_kutu_1_1

# 2) Vişne şurubu
surup_cost = surup * ((seker_unit * 0.1283) + (fruktoz_unit * 0.1582))
print(f"| 2 | VİŞNE ŞURUBU (YMM 0001) | {surup:.2f} | kg | {((seker_unit * 0.1283) + (fruktoz_unit * 0.1582)):.4f} | {surup_cost:.2f} |")
direkt_toplam += surup_cost

# 3) Teneke kutu 1/1
kutu_cost = kutu_1_1 * kutu_1_1_unit
print(f"| 3 | TENEKE KUTU 1/1 (AMB 0013) | {kutu_1_1:.0f} | ADET | {kutu_1_1_unit:.4f} | {kutu_cost:.2f} |")
direkt_toplam += kutu_cost

# 3b) Teneke kapak 1/1
kapak_cost = kapak_1_1 * kapak_1_1_unit
print(f"| 3b | TENEKE KAPAK 1/1 (AMB 0146) | {kapak_1_1:.0f} | ADET | {kapak_1_1_unit:.4f} | {kapak_cost:.2f} |")
direkt_toplam += kapak_cost

# 4) Etiket 1/1
etiket_cost = etiket_1_1 * etiket_unit
print(f"| 4 | ETİKET 1/1 (AMB 00123) | {etiket_1_1:.0f} | ADET | {etiket_unit:.4f} | {etiket_cost:.2f} |")
direkt_toplam += etiket_cost

# 4b) Karton kutu 1/1
karton_cost = karton_kutu_1_1 * karton_unit
print(f"| 4b | KARTON KUTU 1/1 (AMB 0025) | {karton_kutu_1_1:.2f} | ADET | {karton_unit:.4f} | {karton_cost:.2f} |")
direkt_toplam += karton_cost

# 5) İşçilik
print(f"| 5 | İŞÇİLİK (35 kişi × 30.000 TL) | - | - | {iscilik_per_kutu:.4f} | {iscilik_per_kutu:.2f} |")
direkt_toplam += iscilik_per_kutu

# 6) Doğalgaz+Elektrik (henüz yok)
print(f"| 6 | DOĞALGAZ + ELEKTRİK | - | - | - | 0,00 |")

# Genel gider %20
genel_gider = (direkt_toplam) * 0.20
print(f"| 7 | GENEL GİDER (%20) | - | - | - | {genel_gider:.2f} |")

toplam = direkt_toplam + genel_gider
print(f"| **TOPLAM** | - | - | - | - | **{toplam:.2f}** |")
