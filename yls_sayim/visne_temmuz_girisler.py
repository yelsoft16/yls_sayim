import frappe
from collections import defaultdict

# Vişne hammaddesi kodları
hammadde_codes = ('HMV 0001', 'HMV 0002')

# TÜM İRSALİYELER (Temmuz 2026)
print('## TEMMUZ 2026 VİŞNE HAMMADDE İRSALİYELERİ')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.item_code, pri.item_name, pri.qty, pri.uom
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code IN %(codes)s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pri.item_code, pr.posting_date
""", {"codes": hammadde_codes}, as_dict=True)

print(f'- İrsaliye kalem sayısı: {len(irs_rows)}')

# Tedarikçi-ürün bazlı
irs_totals = defaultdict(lambda: {'qty': 0.0, 'fatura': 0})
irs_set = set()
for r in irs_rows:
    irs_set.add(r['name'])
    key = (r['supplier_name'], r['item_code'], r['item_name'])
    irs_totals[key]['qty'] += float(r['qty'] or 0)
    irs_totals[key]['fatura'] += 1

print('| Tedarikçi | Ürün | Toplam Miktar (kg) |')
print('|---|---|---:|')
for (sup, code, name), data in sorted(irs_totals.items(), key=lambda x: -x[1]['qty']):
    print(f"| {sup} | {code} - {name} | {data['qty']:,.2f} |")

# Evrak bazında detay
print('\n## İRSALİYE BAZINDA DETAY')
print('| Tarih | Evrak No | Tedarikçi | Ürün | Miktar |')
print('|---|---|---|---|---:|')
for r in irs_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['qty'] or 0):,.2f} |")

# TÜM FATURALAR (Temmuz 2026)
print('\n\n## TEMMUZ 2026 VİŞNE HAMMADDE FATURALARI')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.item_code, c.item_name, c.qty, c.uom, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code IN %(codes)s
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY c.item_code, p.posting_date
""", {"codes": hammadde_codes}, as_dict=True)

print(f'- Fatura kalem sayısı: {len(fat_rows)}')

fat_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0, 'count': 0})
fat_set = set()
for r in fat_rows:
    fat_set.add(r['name'])
    key = (r['supplier_name'], r['item_code'], r['item_name'])
    fat_totals[key]['qty'] += float(r['qty'] or 0)
    fat_totals[key]['amount'] += float(r['amount'] or 0)
    fat_totals[key]['count'] += 1

print('\n## TEDARİKÇİ-ÜRÜN BAZLI FATURA TOPLAMI')
print('| Tedarikçi | Ürün | Fatura Sayısı | Toplam Miktar (kg) | Toplam Tutar (TL) | Ortalama Fiyat |')
print('|---|---|---:|---:|---:|---:|')
for (sup, code, name), data in sorted(fat_totals.items(), key=lambda x: -x[1]['qty']):
    avg = data['amount'] / data['qty'] if data['qty'] else 0
    print(f"| {sup} | {code} - {name} | {data['count']} | {data['qty']:,.2f} | {data['amount']:,.2f} | {avg:,.4f} |")

# Fatura detay
print('\n## FATURA DETAY')
print('| Tarih | Evrak No | Bill No | Tedarikçi | Ürün | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---:|---:|---:|')
for r in fat_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['qty'] or 0):,.2f} | {float(r['rate'] or 0):,.2f} | {float(r['amount'] or 0):,.2f} |")

# Karşılaştırma: İrsaliye vs Fatura
print('\n## İRSALİYE vs FATURA KARŞILAŞTIRMASI')
print('| Tedarikçi - Ürün | İrsaliye (kg) | Fatura (kg) | Fark (kg) |')
print('|---|---:|---:|---:|')
all_keys = set(irs_totals.keys()) | set(fat_totals.keys())
for key in sorted(all_keys, key=lambda x: -fat_totals[x]['qty'] if x in fat_totals else -irs_totals[x]['qty']):
    irs_qty = irs_totals[key]['qty']
    fat_qty = fat_totals[key]['qty']
    diff = irs_qty - fat_qty
    sup, code, name = key
    print(f"| {sup} - {code} | {irs_qty:,.2f} | {fat_qty:,.2f} | {diff:,.2f} |")

# Toplam
total_irs = sum(data['qty'] for data in irs_totals.values())
total_fat = sum(data['qty'] for data in fat_totals.values())
total_amt = sum(data['amount'] for data in fat_totals.values())
print(f'\n## GENEL TOPLAM')
print(f'- Toplam irsaliye: {len(irs_set)} evrak, {total_irs:,.2f} kg')
print(f'- Toplam fatura: {len(fat_set)} evrak, {total_fat:,.2f} kg')
print(f'- Fark: {total_irs - total_fat:,.2f} kg')
print(f'- Toplam tutar: {total_amt:,.2f} TL')
