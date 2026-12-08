import frappe
from collections import defaultdict

# Tüm HMV 0001 (VİŞNE) irsaliyelerini görelim - kimden gelmiş?
print('## TÜM HMV 0001 (VİŞNE) İRSALİYELERİ')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.qty, pri.rate
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = 'HMV 0001'
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", as_dict=True)

print(f'- İrsaliye sayısı: {len(irs_rows)}')
print('| Tarih | Evrak No | Tedarikçi Kodu | Tedarikçi Adı | Miktar |')
print('|---|---|---|---|---:|')

total = 0.0
sup_totals = defaultdict(float)
sup_names = {}
for r in irs_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['supplier']} | {r['supplier_name']} | {float(r['qty']):.2f} |")
    total += float(r['qty'] or 0)
    sup_totals[r['supplier']] += float(r['qty'] or 0)
    sup_names[r['supplier']] = r['supplier_name']

print(f'\n## TEDARİKÇİ BAZLI TOPLAM')
for sup, t in sup_totals.items():
    print(f"- {sup} ({sup_names[sup]}): {t:.2f} kg")
print(f"\n- **TOPLAM: {total:.2f} kg**")

# Tüm HMV 0001 faturaları
print('\n## TÜM HMV 0001 (VİŞNE) FATURALARI')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = 'HMV 0001'
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY p.posting_date
""", as_dict=True)

print(f'- Fatura sayısı: {len(fat_rows)}')
print('| Tarih | Evrak No | Bill No | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---|---:|---:|---:|')
total_fat = 0.0
total_amount = 0.0
sup_fat_totals = defaultdict(float)
for r in fat_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['supplier_name']} | {float(r['qty']):.2f} | {float(r['rate']):.2f} | {float(r['amount']):.2f} |")
    total_fat += float(r['qty'] or 0)
    total_amount += float(r['amount'] or 0)
    sup_fat_totals[r['supplier_name']] += float(r['qty'] or 0)

print(f'\n- Fatura toplam: {total_fat:.2f} kg')
print(f'- Fatura tutar toplam: {total_amount:.2f} TL')

# Tedarikçi bazlı fatura
print('\n## Tedarikçi bazlı fatura')
for sup, t in sup_fat_totals.items():
    print(f"- {sup}: {t:.2f} kg")

# Stok hareketleri
print('\n## STOK HAREKETLERİ (HMV 0001 - VİŞNE)')
sle_rows = frappe.db.sql("""
    SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
    FROM `tabStock Ledger Entry`
    WHERE item_code = 'HMV 0001'
      AND docstatus = 1
      AND is_cancelled = 0
      AND posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY posting_date, posting_time
""", as_dict=True)
print(f'- Toplam hareket: {len(sle_rows)}')
for r in sle_rows:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")
