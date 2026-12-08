import frappe
from collections import defaultdict

code = 'YRD 0004'

# Ürün bilgisi
item = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE name = %s
""", (code,), as_dict=True)

if item:
    print('## ÜRÜN BİLGİSİ')
    print(f'- Ürün Kodu: {item[0]["name"]}')
    print(f'- Ürün Adı: {item[0]["item_name"]}')
    print(f'- Stok Birimi: {item[0]["stock_uom"]}')
    print()

# Faturalar
fat_rows = frappe.db.sql("""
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
      AND c.item_code = %s
    ORDER BY p.posting_date DESC, p.creation DESC
""", (code,), as_dict=True)

print('## SİTRİK ASİT FATURALARI')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Miktar | Birim | Birim Fiyat | Tutar | KDV Dahil | Kalan |')
print('|---|---|---|---|---:|---|---:|---:|---:|---:|')

if not fat_rows:
    print('| - | - | - | - | - | - | - | - | - | - |')
else:
    total = 0.0
    total_kdv_dahil = 0.0
    fatura_set = set()
    for r in fat_rows:
        if r['evrak_no'] not in fatura_set:
            fatura_set.add(r['evrak_no'])
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['supplier']} ({r['supplier_name']}) | {r['bill_no'] or ''} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
        total += float(r['amount'] or 0)
        total_kdv_dahil += float(r['kdv_dahil'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | **{total:.2f}** | **{total_kdv_dahil:.2f}** | - |")
    print(f"\nFatura sayısı: {len(fatura_set)}")
    print(f"Toplam KDV Hariç: {total:.2f} TL")
    print(f"Toplam KDV Dahil: {total_kdv_dahil:.2f} TL")

# KDV detayları
if fat_rows:
    first_fat = fat_rows[0]['evrak_no']
    print(f'\n## İLK FATURANIN KDV DETAYI: {first_fat}')
    kdv_rows = frappe.db.sql("""
        SELECT account_head, description, rate, tax_amount
        FROM `tabPurchase Taxes and Charges`
        WHERE parent = %s
        ORDER BY idx
    """, (first_fat,), as_dict=True)
    if kdv_rows:
        print('| Hesap | Açıklama | Oran | Tutar |')
        print('|---|---|---:|---:|')
        for k in kdv_rows:
            print(f"| {k['account_head']} | {k['description']} | {float(k['rate']):.2f}% | {float(k['tax_amount']):.2f} |")

# Tedarikçi bazlı özet
print('\n## Tedarikçi Bazlı Özet')
sup_totals = defaultdict(float)
sup_count = defaultdict(int)
for r in fat_rows:
    sup = r['supplier']
    sup_totals[sup] += float(r['amount'] or 0)
    sup_count[sup] += 1
if sup_totals:
    print('| Tedarikçi | Fatura | Tutar (KDV Hariç) |')
    print('|---|---:|---:|')
    for sup, t in sorted(sup_totals.items(), key=lambda x: -x[1]):
        sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
        print(f"| {sup_name} ({sup}) | {sup_count[sup]} | {t:.2f} |")

# Stok durumu
print('\n## STOK DURUMU')
stok = frappe.db.sql("""
    SELECT qty_after_transaction, incoming_rate
    FROM `tabStock Ledger Entry`
    WHERE item_code = %s AND docstatus = 1 AND is_cancelled = 0
    ORDER BY posting_date DESC, posting_time DESC, creation DESC
    LIMIT 5
""", (code,), as_dict=True)
if stok:
    print('| Tarih | Hareket | Miktar | Birim Fiyat |')
    print('|---|---|---:|---:|')
    for s in stok:
        print(f" - | - | {float(s['qty_after_transaction'] or 0):.2f} | {float(s['incoming_rate'] or 0):.2f} |")
else:
    print('Stok hareketi yok')
