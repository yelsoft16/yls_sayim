import frappe
from collections import defaultdict

# Şeftali ürünleri
seftali_codes = ('MMŞ 0001', 'MMŞ 0002', 'MMŞ 0005', 'MMŞ 0008', 'MMŞ 0011',
                 'HMŞ 0001', 'YMŞ 0001', 'YMM 0009', 'YRD 0033')

# 1) ŞEFTALİ ÜRETİM EVRAKLARI (28 Temmuz 2026)
print('## 1. ŞEFTALİ ÜRETİM EVRAKLARI')
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code IN %(codes)s
      )
    ORDER BY se.posting_date
""", {"codes": seftali_codes}, as_dict=True)
print(f'Toplam evrak: {len(se_list)}')

# Her evrakta kullanılan ŞEFTALİ (HMŞ 0001) hammaddesi
print('\n## 2. EVRAK BAZINDA HAMMADDE KULLANIMI')
total_uretilen = defaultdict(float)
total_hammadde = 0.0
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)
    
    hammadde_used = 0.0
    products = []
    for it in items:
        if it['s_warehouse'] and it['item_code'] == 'HMŞ 0001':
            hammadde_used += float(it['qty'] or 0)
        if it['t_warehouse']:
            products.append((it['item_code'], it['item_name'], float(it['qty'] or 0)))
    
    print(f"\n### {s['name']} ({s['posting_date']})")
    print(f"  Hammadde: {hammadde_used:.2f} kg")
    for code, name, qty in products:
        print(f"  Üretilen: {code} - {name}: {qty:.2f}")
        total_uretilen[(code, name)] += qty
    
    total_hammadde += hammadde_used

# 3) Randıman hesabı
print('\n\n## 3. ÜRÜN BAZLI ÜRETİM')
print('| Ürün Kodu - Ürün Adı | Toplam | Birim |')
print('|---|---:|---|')
for (code, name), qty in sorted(total_uretilen.items(), key=lambda x: -x[1]):
    print(f"| {code} - {name} | {qty:,.2f} | ADET/Kg |")

# 4) ŞEFTALİ İRSALİYELERİ (varsa)
print('\n## 4. ŞEFTALİ İRSALİYELERİ (2026)')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.qty, pri.uom
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = 'HMŞ 0001'
      AND pr.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
    ORDER BY pr.posting_date
""", as_dict=True)

total_irs = 0.0
if irs_rows:
    print('| Tarih | Evrak No | Tedarikçi | Miktar |')
    print('|---|---|---|---:|')
    seen = set()
    for r in irs_rows:
        if r['name'] in seen:
            continue
        seen.add(r['name'])
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {float(r['qty'] or 0):,.2f} |")
        total_irs += float(r['qty'] or 0)
    print(f'\n- **Toplam irsaliye: {len(seen)} evrak, {total_irs:,.2f} kg**')
else:
    print('İrsaliye bulunamadı')

# 5) ŞEFTALİ FATURALARI
print('\n## 5. ŞEFTALİ FATURALARI (2026)')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = 'HMŞ 0001'
      AND p.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
    ORDER BY p.posting_date
""", as_dict=True)

if fat_rows:
    total_fat = 0.0
    total_amount = 0.0
    print('| Tarih | Evrak No | Tedarikçi | Bill No | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---:|---:|---:|')
    for r in fat_rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['bill_no'] or ''} | {float(r['qty'] or 0):,.2f} | {float(r['rate'] or 0):,.2f} | {float(r['amount'] or 0):,.2f} |")
        total_fat += float(r['qty'] or 0)
        total_amount += float(r['amount'] or 0)
    print(f'\n- **Toplam fatura: {len(fat_rows)} evrak, {total_fat:,.2f} kg, {total_amount:,.2f} TL**')
    if total_fat:
        print(f'- **Ortalama birim fiyat: {total_amount / total_fat:,.4f} TL/kg**')
else:
    print('Fatura bulunamadı')

# 6) Randıman
print('\n## 6. ŞEFTALİ RANDIMANI')
print(f'- Toplam hammadde (HMŞ 0001 üretimde kullanılan): {total_hammadde:,.2f} kg')
print(f'- İrsaliye toplamı: {total_irs:,.2f} kg')
print(f'- Fark: {total_irs - total_hammadde:,.2f} kg')
if total_hammadde > 0:
    print(f'\n### Üretilen Ürünler:')
    for (code, name), qty in total_uretilen.items():
        if code.startswith('MMŞ') and 'KONSERVE' in name.upper():
            print(f'  - {code} - {name}: {qty:,.0f} ADET')
            rand = total_hammadde / qty
            print(f'    **Randıman: {rand:.4f} kg/kutu**')
