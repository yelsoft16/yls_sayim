import frappe
from collections import defaultdict

# Frambuaz item kodlarını bul
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%frambuaz%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%frambuaz%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%ahududu%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%rubus%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%raspberry%'
""", as_dict=True)

print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
print('|---|---|---|')
for it in items:
    print(f'| {it["name"]} | {it["item_name"]} | {it["stock_uom"] or ""} |')

if not items:
    print('\nFrambuaz ürünü bulunamadı')
    raise SystemExit

codes = tuple(it['name'] for it in items)

# Faturalar
fat_rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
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
      AND c.item_code IN %(codes)s
    ORDER BY p.posting_date DESC, p.creation DESC
""", {"codes": codes}, as_dict=True)

print('\n## ALINAN FRAMBUAZ FATURALARI')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Ürün | Miktar | Birim | Birim Fiyat | Tutar | KDV Dahil | Kalan |')
print('|---|---|---|---|---|---:|---|---:|---:|---:|---:|')

if not fat_rows:
    print('| - | - | - | - | - | - | - | - | - | - | - |')
else:
    total = 0.0
    total_kdv_dahil = 0.0
    fatura_set = set()
    for r in fat_rows:
        if r['evrak_no'] not in fatura_set:
            fatura_set.add(r['evrak_no'])
        sup = r['supplier']
        sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} ({sup_name}) | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
        total += float(r['amount'] or 0)
        total_kdv_dahil += float(r['kdv_dahil'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | - | **{total:.2f}** | **{total_kdv_dahil:.2f}** | - |")
    print(f"\nFatura sayısı: {len(fatura_set)}")
    print(f"Toplam KDV Hariç: {total:.2f} TL")
    print(f"Toplam KDV Dahil: {total_kdv_dahil:.2f} TL")

# Tedarikçi bazlı özet
print('\n## Tedarikçi Bazlı Özet')
sup_totals = defaultdict(float)
for r in fat_rows:
    sup = r['supplier']
    sup_totals[sup] += float(r['amount'] or 0)
if sup_totals:
    print('| Tedarikçi | Tutar |')
    print('|---|---:|')
    for sup, t in sorted(sup_totals.items(), key=lambda x: -x[1]):
        sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
        print(f"| {sup} ({sup_name}) | {t:.2f} |")

# İrsaliyeler de karşılaştırmak için
print('\n## İRSALİYELER (Purchase Receipt)')
irs_rows = frappe.db.sql("""
    SELECT
        pr.name AS evrak_no,
        pr.posting_date,
        pr.supplier,
        pri.qty,
        pri.rate,
        pri.amount
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code IN %(codes)s
    ORDER BY pr.posting_date DESC
""", {"codes": codes}, as_dict=True)

if irs_rows:
    print('| Tarih | Evrak No | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---:|---:|---:|')
    for r in irs_rows:
        sup = r['supplier']
        sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} ({sup_name}) | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
