import frappe
from collections import defaultdict

raw_code = 'HMV 0002'  # sapsız vişne (hammadde)
boy2_code = 'YMV 0002'  # 2. boy vişne (yan ürün)
konserve_5_1 = 'MMV 0001-1'  # VİŞNE KONSERVESİ 5/1 Kg TNK
konserve_1_1 = 'MMV 0004'  # VİŞNE KONSERVESİ 1/1 Kg TNK
furikon = 'MMV 0007'  # VİŞNE KONSERVESİ 5/1 Kg (FURİKON)

print('## ÜRETİM KAYNAKLARI (Hangi ürün hangi hammaddeden)')
print()
print('### Doğrudan sapsız vişneden (HMV 0002) üretilen:')
print('- MMV 0001-1: VİŞNE KONSERVESİ 5/1 Kg TNK')
print('- MMV 0004: VİŞNE KONSERVESİ 1/1 Kg TNK')
print()
print('### 2. boy vişneden (YMV 0002) üretilen:')
print('- MMV 0007: VİŞNE KONSERVESİ 5/1 Kg (FURİKON)')
print()

# 1) Sapsız vişne (HMV 0002) irsaliyeleri
irs_raw = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pri.qty
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", (raw_code,), as_dict=True)

# Tekilleştirme + veri hatası filtresi
seen = set()
irs_rows = []
for r in irs_raw:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    if float(r['qty'] or 0) > 50000:
        continue
    irs_rows.append(r)
sapsiz_visne_irsaliye = sum(float(r['qty'] or 0) for r in irs_rows)
print(f'## 1. SAPSIZ VİŞNE İRSALİYE TOPLAMI (HMV 0002)')
print(f'- İrsaliye sayısı: {len(irs_rows)}')
print(f'- Toplam: **{sapsiz_visne_irsaliye:.2f} kg**')

# 2) 5/1 konserve (MMV 0001-1) üretimi
konserve_5_1_rows = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
""", (konserve_5_1,), as_dict=True)
konserve_5_1_toplam = sum(float(r['qty'] or 0) for r in konserve_5_1_rows)
print(f'\n## 2. VİŞNE KONSERVESİ 5/1 ÜRETİMİ (MMV 0001-1)')
print(f'- Evrak: {len(konserve_5_1_rows)}')
print(f'- Toplam: **{konserve_5_1_toplam:.0f} adet**')

# 3) 1/1 konserve (MMV 0004) üretimi
konserve_1_1_rows = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
""", (konserve_1_1,), as_dict=True)
konserve_1_1_toplam = sum(float(r['qty'] or 0) for r in konserve_1_1_rows)
print(f'\n## 3. VİŞNE KONSERVESİ 1/1 ÜRETİMİ (MMV 0004)')
print(f'- Evrak: {len(konserve_1_1_rows)}')
print(f'- Toplam: **{konserve_1_1_toplam:.0f} adet**')

# 4) 2. boy vişne üretimi
boy2_rows = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
""", (boy2_code,), as_dict=True)
boy2_toplam = sum(float(r['qty'] or 0) for r in boy2_rows)
print(f'\n## 4. 2. BOY VİŞNE ÜRETİMİ (YMV 0002)')
print(f'- Evrak: {len(boy2_rows)}')
print(f'- Toplam: **{boy2_toplam:.2f} kg**')

# 5) FURİKON üretimi
furikon_rows = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
""", (furikon,), as_dict=True)
furikon_toplam = sum(float(r['qty'] or 0) for r in furikon_rows)
print(f'\n## 5. FURİKON ÜRETİMİ (MMV 0007)')
print(f'- Evrak: {len(furikon_rows)}')
print(f'- Toplam: **{furikon_toplam:.0f} adet**')

# 6) Sapsız vişne kullanımı - sadece MMV 0001-1 + MMV 0004 üreten evraklarda
konserve_evraklar = set([r['name'] for r in konserve_5_1_rows] + [r['name'] for r in konserve_1_1_rows])
print(f'\n## 6. SAPSIZ VİŞNE KULLANIMI (HMV 0002)')
print(f'  Toplam {len(konserve_evraklar)} konserve evrağında')

raw_used_rows = frappe.db.sql("""
    SELECT sed.parent, sed.qty
    FROM `tabStock Entry Detail` sed
    WHERE sed.parent IN %(names)s
      AND sed.item_code = %(c)s
      AND sed.s_warehouse IS NOT NULL
""", {"names": tuple(konserve_evraklar) if konserve_evraklar else ('',), "c": raw_code}, as_dict=True)

# Evrak başına sapsız vişne
raw_by_evrak = defaultdict(float)
for r in raw_used_rows:
    raw_by_evrak[r['parent']] += float(r['qty'] or 0)

sapsiz_visne_konserve = sum(raw_by_evrak.values())
print(f'- Sadece konserve üretim evraklarındaki sapsız vişne toplamı: **{sapsiz_visne_konserve:.2f} kg**')

# 7) 2. boy vişne kullanımı (FURİKON üreten evraklarda)
furikon_evraklar = set([r['name'] for r in furikon_rows])
print(f'\n## 7. 2. BOY VİŞNE KULLANIMI (YMV 0002)')
print(f'  Toplam {len(furikon_evraklar)} FURİKON evrağında')

boy2_used_rows = frappe.db.sql("""
    SELECT sed.parent, sed.qty
    FROM `tabStock Entry Detail` sed
    WHERE sed.parent IN %(names)s
      AND sed.item_code = %(c)s
      AND sed.s_warehouse IS NOT NULL
""", {"names": tuple(furikon_evraklar) if furikon_evraklar else ('',), "c": boy2_code}, as_dict=True)

boy2_by_evrak = defaultdict(float)
for r in boy2_used_rows:
    boy2_by_evrak[r['parent']] += float(r['qty'] or 0)

boy2_used_in_furikon = sum(boy2_by_evrak.values())
print(f'- FURİKON üretiminde kullanılan 2. boy vişne: **{boy2_used_in_furikon:.2f} kg**')

# ============== RANDIMAN HESAPLARI ==============
print('\n\n## ===========================================')
print('## RANDIMAN HESAPLARI')
print('## ===========================================\n')

print('### A) VİŞNE KONSERVESİ 5/1 (MMV 0001-1) RANDIMANI')
print(f'   Hammadde: sapsız vişne (HMV 0002)')
print(f'   - Üretilen kutu: {konserve_5_1_toplam:.0f}')
print(f'   - Kullanılan hammadde: {sapsiz_visne_konserve:.2f} kg')
if konserve_5_1_toplam > 0:
    rand_5_1 = sapsiz_visne_konserve / konserve_5_1_toplam
    print(f'   - **Randıman: {rand_5_1:.4f} kg/adet**')

print('\n### B) VİŞNE KONSERVESİ 1/1 (MMV 0004) RANDIMANI')
print(f'   Hammadde: sapsız vişne (HMV 0002)')
# 1/1 için harcanan hammaddeyi bul - üretildiği evraktaki (MAT-STE-2026-00217) sapsız vişne
evrak_1_1 = konserve_1_1_rows[0]['name'] if konserve_1_1_rows else None
if evrak_1_1:
    raw_for_1_1 = raw_by_evrak.get(evrak_1_1, 0.0)
    print(f'   - Üretilen kutu: {konserve_1_1_toplam:.0f}')
    print(f'   - Kullanılan hammadde (evrak {evrak_1_1}): {raw_for_1_1:.2f} kg')
    if konserve_1_1_toplam > 0:
        rand_1_1 = raw_for_1_1 / konserve_1_1_toplam
        print(f'   - **Randıman: {rand_1_1:.4f} kg/adet**')
else:
    print(f'   - 1/1 üretim evrağı bulunamadı')

print('\n### C) FURİKON 5/1 (MMV 0007) RANDIMANI')
print(f'   Hammadde: 2. boy vişne (YMV 0002)')
print(f'   - Üretilen kutu: {furikon_toplam:.0f}')
print(f'   - Kullanılan 2. boy vişne: {boy2_used_in_furikon:.2f} kg')
if furikon_toplam > 0:
    rand_furikon = boy2_used_in_furikon / furikon_toplam
    print(f'   - **Randıman: {rand_furikon:.4f} kg/adet**')

print('\n## ÖZET TABLOSU')
print('| Ürün | Üretim Adedi | Kullanılan Hammadde | Hammadde Tipi | Randıman (kg/adet) |')
print('|---|---:|---:|---|---:|')
print(f"| VİŞNE KONSERVESİ 5/1 (MMV 0001-1) | {konserve_5_1_toplam:.0f} | {sapsiz_visne_konserve:.2f} | Sapsız vişne (HMV 0002) | {sapsiz_visne_konserve / konserve_5_1_toplam:.4f} |" if konserve_5_1_toplam else '')
if evrak_1_1:
    raw_for_1_1 = raw_by_evrak.get(evrak_1_1, 0.0)
    print(f"| VİŞNE KONSERVESİ 1/1 (MMV 0004) | {konserve_1_1_toplam:.0f} | {raw_for_1_1:.2f} | Sapsız vişne (HMV 0002) | {raw_for_1_1 / konserve_1_1_toplam:.4f} |" if konserve_1_1_toplam else '')
print(f"| FURİKON 5/1 (MMV 0007) | {furikon_toplam:.0f} | {boy2_used_in_furikon:.2f} | 2. boy vişne (YMV 0002) | {boy2_used_in_furikon / furikon_toplam:.4f} |" if furikon_toplam else '')

print(f'\n## STOK KONTROL')
print(f'- Sapsız vişne irsaliye: {sapsiz_visne_irsaliye:.2f} kg')
print(f'- Sapsız vişne konserve üretimde kullanılan: {sapsiz_visne_konserve:.2f} kg')
print(f'- Fark (stokta kalan): {sapsiz_visne_irsaliye - sapsiz_visne_konserve:.2f} kg')
