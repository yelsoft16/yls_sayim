import frappe
from collections import defaultdict

# 1) HMV 0001 (VİŞNE, saplı) item'ı bul
item = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE name = 'HMV 0001' OR name = 'HMV 0002' OR LOWER(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'i̇', 'i')) LIKE '%sapsiz%' OR LOWER(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'i̇', 'i')) LIKE '%sapli%'
""", as_dict=True)

print('## VİŞNE İTEMLERİ (saplı/sapsız)')
print('| Ürün Kodu | Ürün Adı | Birim |')
print('|---|---|---|')
for it in item:
    print(f"| {it['name']} | {it['item_name']} | {it['stock_uom'] or ''} |")

# 2) HMV 0001 (VİŞNE, saplı) için irsaliyeleri kontrol et
print('\n## HMV 0001 (VİŞNE, SAPLI) İRSALİYELERİ')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.qty, pri.rate
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = 'HMV 0001'
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", as_dict=True)

seen = set()
unique_irs = []
for r in irs_rows:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    unique_irs.append(r)

print(f'- İrsaliye sayısı: {len(unique_irs)}')
total_irs = sum(float(r['qty'] or 0) for r in unique_irs)
print(f'- Toplam: {total_irs:.2f} kg')
if unique_irs:
    print('| Tarih | Evrak No | Tedarikçi | Miktar |')
    print('|---|---|---|---:|')
    for r in unique_irs:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {float(r['qty']):.2f} |")

# 3) HMV 0001 faturaları
print('\n## HMV 0001 (VİŞNE, SAPLI) FATURALARI')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = 'HMV 0001'
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY p.posting_date
""", as_dict=True)

seen = set()
unique_fat = []
for r in fat_rows:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    unique_fat.append(r)
print(f'- Fatura sayısı: {len(unique_fat)}')
total_fat = sum(float(r['qty'] or 0) for r in unique_fat)
total_amount = sum(float(r['amount'] or 0) for r in unique_fat)
print(f'- Toplam: {total_fat:.2f} kg')
print(f'- Toplam tutar: {total_amount:.2f} TL')
if unique_fat:
    print('| Tarih | Evrak No | Bill No | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---:|---:|---:|')
    for r in unique_fat:
        print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['supplier_name']} | {float(r['qty']):.2f} | {float(r['rate']):.2f} | {float(r['amount']):.2f} |")

# 4) Stok hareketleri
print('\n## HMV 0001 STOK HAREKETLERİ')
sle_rows = frappe.db.sql("""
    SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
    FROM `tabStock Ledger Entry`
    WHERE item_code = 'HMV 0001'
      AND docstatus = 1
      AND is_cancelled = 0
    ORDER BY posting_date, posting_time
""", as_dict=True)
print(f'- Toplam hareket: {len(sle_rows)}')
for r in sle_rows[:30]:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")
