import frappe
from collections import defaultdict

# 1) Faturadan gelen (kesinleşmiş)
print('## FABRİKAYA GELEN VİŞNE (FATURA BAZLI, KESİNLEŞMİŞ)')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.item_code, c.item_name, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code IN ('HMV 0001', 'HMV 0002')
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY c.item_code, p.posting_date
""", as_dict=True)

# Tedarikçi-ürün bazlı
fat_totals = defaultdict(lambda: {'qty': 0.0, 'amount': 0.0, 'count': 0})
for r in fat_rows:
    key = (r['item_code'], r['item_name'], r['supplier_name'])
    fat_totals[key]['qty'] += float(r['qty'] or 0)
    fat_totals[key]['amount'] += float(r['amount'] or 0)
    fat_totals[key]['count'] += 1

print('\n### FATURA ÖZETİ (Tedarikçi Bazlı)')
print('| Ürün | Tedarikçi | Fatura | Toplam (kg) | Tutar (TL) | Ortalama Fiyat |')
print('|---|---|---:|---:|---:|---:|')
for (code, name, sup), data in sorted(fat_totals.items(), key=lambda x: -x[1]['qty']):
    avg = data['amount'] / data['qty'] if data['qty'] else 0
    print(f"| {code} - {name} | {sup} | {data['count']} | {data['qty']:,.2f} | {data['amount']:,.2f} | {avg:,.4f} |")

# 2) İrsaliye bazlı (faturasız dahil)
print('\n## FABRİKAYA GELEN VİŞNE (İRSALİYE BAZLI)')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.item_code, pri.item_name, pri.qty
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code IN ('HMV 0001', 'HMV 0002')
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pri.item_code, pr.posting_date
""", as_dict=True)

irs_totals = defaultdict(lambda: {'qty': 0.0, 'count': 0})
for r in irs_rows:
    key = (r['item_code'], r['item_name'], r['supplier_name'])
    irs_totals[key]['qty'] += float(r['qty'] or 0)
    irs_totals[key]['count'] += 1

print('\n### İRSALİYE ÖZETİ (Tedarikçi Bazlı)')
print('| Ürün | Tedarikçi | İrsaliye | Toplam (kg) |')
print('|---|---|---:|---:|')
for (code, name, sup), data in sorted(irs_totals.items(), key=lambda x: -x[1]['qty']):
    print(f"| {code} - {name} | {sup} | {data['count']} | {data['qty']:,.2f} |")

# 3) Karşılaştırma
print('\n## KARŞILAŞTIRMA: İRSALİYE vs FATURA')
all_keys = set(irs_totals.keys()) | set(fat_totals.keys())
print('| Ürün | Tedarikçi | İrsaliye (kg) | Fatura (kg) | Fark (kg) |')
print('|---|---|---:|---:|---:|')
for key in sorted(all_keys, key=lambda x: -fat_totals[x]['qty'] if x in fat_totals else -irs_totals[x]['qty']):
    code, name, sup = key
    irs_qty = irs_totals[key]['qty']
    fat_qty = fat_totals[key]['qty']
    diff = irs_qty - fat_qty
    print(f"| {code} | {sup} | {irs_qty:,.2f} | {fat_qty:,.2f} | {diff:,.2f} |")

# 4) Genel Toplam
print('\n## GENEL TOPLAM (İrsaliye - Temmuz 2026)')
print('| Ürün Kodu - Ürün Adı | Toplam (kg) |')
print('|---|---:|')
total_sapli = 0.0
total_sapsiz = 0.0
for (code, name, sup), data in irs_totals.items():
    if code == 'HMV 0001':
        total_sapli += data['qty']
    elif code == 'HMV 0002':
        total_sapsiz += data['qty']
print(f"| **HMV 0001 - VİŞNE (Saplı)** | **{total_sapli:,.2f}** |")
print(f"| **HMV 0002 - SAPSIZ VİŞNE** | **{total_sapsiz:,.2f}** |")
print(f"| **TOPLAM** | **{total_sapli + total_sapsiz:,.2f}** |")
