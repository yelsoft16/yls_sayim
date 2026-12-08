import frappe

# Tüm vişne nakliye faturalarını çek
rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.net_total AS kdv_haric,
        p.grand_total AS kdv_dahil,
        p.outstanding_amount AS kalan,
        c.amount AS kalem_tutari
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND (LOWER(c.item_name) LIKE '%nakliye%' OR LOWER(c.item_name) LIKE '%navlun%'
           OR LOWER(c.item_name) LIKE '%tasima%' OR LOWER(c.item_name) LIKE '%taşıma%'
           OR LOWER(c.item_name) LIKE '%nak%' OR LOWER(c.item_name) LIKE '%lojistik%')
      AND (LOWER(c.item_name) LIKE '%visne%' OR LOWER(c.item_name) LIKE '%vişne%'
           OR LOWER(c.item_name) LIKE '%kiraz%' OR LOWER(c.item_name) LIKE '%anadolu%'
           OR LOWER(c.item_name) LIKE '%aep%' OR LOWER(c.item_name) LIKE '%penkon%')
    ORDER BY p.posting_date ASC
""", as_dict=True)

print('# ==========================================')
print('# VİŞNE NAKLİYE TEVKİFAT HESAP VE ÖZET')
print('# ==========================================\n')

# Her fatura için tevkifat hesabı
toplam_kdv_haric = 0.0
toplam_kdv = 0.0
toplam_tevkifat = 0.0
toplam_odenecek = 0.0

print('| Tarih | Evrak No | Tedarikçi | KDV Hariç | KDV %20 | Tevkifat (%20) | Ödenecek |')
print('|---|---|---|---:|---:|---:|---:|')

for r in rows:
    kdv_haric = float(r['kdv_haric'] or 0)
    kdv = kdv_haric * 0.20
    tevkifat = kdv * 0.20
    odenecek = kdv_haric + kdv - tevkifat

    toplam_kdv_haric += kdv_haric
    toplam_kdv += kdv
    toplam_tevkifat += tevkifat
    toplam_odenecek += odenecek

    sup = r['supplier'] or ''
    print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {kdv_haric:.2f} | {kdv:.2f} | {tevkifat:.2f} | {odenecek:.2f} |")

print(f"| **TOPLAM** | - | - | **{toplam_kdv_haric:.2f}** | **{toplam_kdv:.2f}** | **{toplam_tevkifat:.2f}** | **{toplam_odenecek:.2f}** |")

print('\n## Özet')
print(f'- Fatura sayısı: {len(rows)}')
print(f'- Toplam KDV Hariç: {toplam_kdv_haric:.2f} TL')
print(f'- Toplam KDV (%20): {toplam_kdv:.2f} TL')
print(f'- Toplam Tevkifat (%20): {toplam_tevkifat:.2f} TL')
print(f'- **Toplam Ödenecek: {toplam_odenecek:.2f} TL**')

# Tedarikçi bazlı özet
print('\n## Tedarikçi Bazlı Özet')
sup_totals = {}
sup_count = {}
sup_odenecek = {}
for r in rows:
    sup = r['supplier']
    if not sup:
        sup = 'Bilinmiyor'
    kdv_haric = float(r['kdv_haric'] or 0)
    kdv = kdv_haric * 0.20
    tevkifat = kdv * 0.20
    odenecek = kdv_haric + kdv - tevkifat

    sup_totals[sup] = sup_totals.get(sup, 0.0) + odenecek
    sup_count[sup] = sup_count.get(sup, 0) + 1
    sup_odenecek[sup] = sup_odenecek.get(sup, 0.0) + odenecek

print('| Tedarikçi | Fatura | KDV Hariç | KDV %20 | Tevkifat | Ödenecek |')
print('|---|---:|---:|---:|---:|---:|')
for sup in sorted(sup_totals.keys()):
    sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
    s_rows = [r for r in rows if r['supplier'] == sup]
    s_kdv_haric = sum(float(r['kdv_haric'] or 0) for r in s_rows)
    s_kdv = s_kdv_haric * 0.20
    s_tevkifat = s_kdv * 0.20
    s_odenecek = s_kdv_haric + s_kdv - s_tevkifat
    print(f"| {sup_name} ({sup}) | {len(s_rows)} | {s_kdv_haric:.2f} | {s_kdv:.2f} | {s_tevkifat:.2f} | {s_odenecek:.2f} |")

# Veri girişi önerisi
print('\n## ERPNext\'TE TEVKİFAT DÜZELTMESİ İÇİN ÖNERİ')
print('Her Purchase Invoice için:')
print('1. Purchase Taxes and Charges tablosuna yeni satır ekle:')
print('   - Account Head: KDV Tevkifatı (391.01.0005 veya benzeri)')
print('   - Rate: -20 (%20 tevkifat, negatif)')
print('   - Tax Amount: KDV\'nin %20\'si (negatif olarak)')
print('2. Bu otomatik olarak grand_total ve outstanding_amount\'ı günceller')
