import frappe
from collections import defaultdict

# Namsal Gıda tedarikçisinin tüm faturalarını çek
sup = 'SN 0005'

rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.supplier_name,
        p.bill_no,
        p.bill_date,
        p.net_total AS kdv_haric,
        p.grand_total AS kdv_dahil,
        p.outstanding_amount AS kalan,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier = %s
    ORDER BY p.posting_date DESC, p.creation DESC
""", (sup,), as_dict=True)

print(f'## NAMSAL GIDA TEDARİKÇİSİNİN TÜM FATURALARI (Tedarikçi Kodu: {sup})')
print()

if not rows:
    print('Fatura bulunamadı')
    raise SystemExit

# Tedarikçi adı
sup_name = rows[0].get('supplier_name') or sup
print(f'- Tedarikçi Adı: {sup_name}')

# KDV detayları (ilk fatura için)
first_fat = rows[0]['evrak_no']
kdv_rows = frappe.db.sql("""
    SELECT account_head, description, rate, tax_amount
    FROM `tabPurchase Taxes and Charges`
    WHERE parent = %s
    ORDER BY idx
""", (first_fat,), as_dict=True)
print(f'- KDV Hesap: {kdv_rows[0]["account_head"] if kdv_rows else "N/A"}')
print(f'- KDV Oran: {float(kdv_rows[0]["rate"]):.2f}%' if kdv_rows else '')
print()

print('## FRAMBUAZ İLE İLGİLİ KALEMLER')
print('| Tarih | Evrak No | Bill No | Ürün | Miktar | Birim | Birim Fiyat | Tutar | KDV Dahil | Kalan |')
print('|---|---|---|---|---:|---|---:|---:|---:|---:|')

frambuaz_rows = [r for r in rows if 'frambuaz' in r['item_name'].lower() or 'frambuaz' in r['item_code'].lower() or 'HMF' in r['item_code']]

if not frambuaz_rows:
    print('| - | - | - | - | - | - | - | - | - | - |')
else:
    total = 0.0
    total_kdv_dahil = 0.0
    for r in frambuaz_rows:
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
        total += float(r['amount'] or 0)
        total_kdv_dahil += float(r['kdv_dahil'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | **{total:.2f}** | **{total_kdv_dahil:.2f}** | - |")
    print(f"\nFrambuaz kalem sayısı: {len(frambuaz_rows)}")
    print(f"Toplam KDV Hariç: {total:.2f} TL")
    print(f"Toplam KDV Dahil: {total_kdv_dahil:.2f} TL")

print('\n## NAMSAL\'DAN TÜM FATURALAR (genel)')
print('| Tarih | Evrak No | Bill No | Ürün | Miktar | Birim | Tutar | KDV Dahil | Kalan |')
print('|---|---|---|---|---:|---|---:|---:|---:|')

total_all = 0.0
total_kdv_all = 0.0
fatura_set = set()
for r in rows:
    if r['evrak_no'] not in fatura_set:
        fatura_set.add(r['evrak_no'])
    print(f"| {r['posting_date']} | {r['evrak_no']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['amount'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
    total_all += float(r['amount'] or 0)
    total_kdv_all += float(r['kdv_dahil'] or 0)

print(f"| **TOPLAM** | - | - | - | - | - | **{total_all:.2f}** | **{total_kdv_all:.2f}** | - |")
print(f"\nFatura sayısı: {len(fatura_set)}")
print(f"Toplam KDV Hariç: {total_all:.2f} TL")
print(f"Toplam KDV Dahil: {total_kdv_all:.2f} TL")
