import frappe
from collections import defaultdict

# Vişne nakliye için: ürün adında "vişne" + "nakliye/navlun/lojistik" geçen kalemler
rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.bill_no,
        p.bill_date,
        p.grand_total,
        p.outstanding_amount,
        c.item_code,
        c.item_name,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND (
        LOWER(c.item_name) LIKE '%nakliye%' OR LOWER(c.item_name) LIKE '%navlun%'
        OR LOWER(c.item_name) LIKE '%tasima%' OR LOWER(c.item_name) LIKE '%taşıma%'
        OR LOWER(c.item_name) LIKE '%nak%' OR LOWER(c.item_name) LIKE '%lojistik%'
      )
      AND (
        LOWER(c.item_name) LIKE '%visne%' OR LOWER(c.item_name) LIKE '%vişne%'
        OR LOWER(c.item_name) LIKE '%kiraz%' OR LOWER(c.item_name) LIKE '%anadolu%'
        OR LOWER(c.item_name) LIKE '%aep%' OR LOWER(c.item_name) LIKE '%penkon%'
      )
    ORDER BY p.posting_date DESC, p.creation DESC
""", as_dict=True)

print('# ==========================================')
print('# VİŞNE NAKLİYE FATURALARI')
print('# ==========================================\n')

if not rows:
    print('Kayıt bulunamadı')
    raise SystemExit

# Tedarikçi bazlı özet
sup_totals = defaultdict(float)
sup_count = defaultdict(int)
for r in rows:
    sup = r['supplier']
    if not sup:
        sup = 'Bilinmiyor'
    sup_totals[sup] += float(r['amount'] or 0)
    sup_count[sup] += 1

# Tedarikçi listesi
print('## Tedarikçiler')
print('| Tedarikçi Kodu | Tedarikçi Adı | Fatura Sayısı | Toplam Tutar |')
print('|---|---|---:|---:|')
for sup in sorted(sup_totals.keys(), key=lambda x: -sup_totals[x]):
    sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
    print(f"| {sup} | {sup_name} | {sup_count[sup]} | {sup_totals[sup]:.2f} |")

print('\n## Tüm Faturalar')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Ürün/Hizmet | Miktar | Birim Fiyat | Tutar | Kalan |')
print('|---|---|---|---|---|---:|---:|---:|---:|')

total = 0.0
for r in rows:
    sup = r['supplier'] or ''
    print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['outstanding_amount'] or 0):.2f} |")
    total += float(r['amount'] or 0)

print(f"| **TOPLAM** | - | - | - | - | - | - | **{total:.2f}** | - |")

print(f'\n## Genel')
print(f'- Toplam fatura: {len({r["evrak_no"] for r in rows})}')
print(f'- Toplam kalem: {len(rows)}')
print(f'- Toplam tutar: **{total:.2f} TL**')

# Tedarikçi bazlı fatura listesi
print('\n## Tedarikçi Bazlı Detay')
for sup in sorted(sup_totals.keys(), key=lambda x: -sup_totals[x]):
    sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
    sup_rows = [r for r in rows if r['supplier'] == sup]
    print(f'\n### {sup_name} ({sup})')
    print('| Tarih | Evrak No | Tutar |')
    print('|---|---|---:|')
    for r in sup_rows:
        print(f"| {r['posting_date']} | {r['evrak_no']} | {float(r['amount'] or 0):.2f} |")
    print(f"| **TOPLAM** | - | **{sup_totals[sup]:.2f}** |")
