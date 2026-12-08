import frappe
from collections import defaultdict

# GÖL MEYVE SEBZE tedarikçisini bul
suppliers = frappe.db.sql("""
    SELECT name, supplier_name
    FROM `tabSupplier`
    WHERE LOWER(supplier_name) LIKE '%gol%meyve%'
       OR LOWER(supplier_name) LIKE '%göl meyve%'
       OR LOWER(supplier_name) LIKE '%golmeyve%'
       OR LOWER(name) LIKE '%gol%'
    ORDER BY supplier_name
""", as_dict=True)

if not suppliers:
    print('Göl Meyve Sebze tedarikçisi bulunamadı')
    raise SystemExit

print('| Tedarikçi Kodu | Tedarikçi Adı |')
print('|---|---|')
for s in suppliers:
    print(f"| {s['name']} | {s['supplier_name']} |")

sup_codes = tuple(s['name'] for s in suppliers)

rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.bill_no,
        p.bill_date,
        p.net_total AS kdv_haric,
        p.grand_total AS kdv_dahil,
        p.outstanding_amount AS kalan,
        p.total_taxes_and_charges AS kdv_tutari,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier IN %(codes)s
    ORDER BY p.posting_date DESC, p.creation DESC
""", {"codes": sup_codes}, as_dict=True)

print('\n## Tüm Faturalar')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Ürün | Miktar | Birim | Birim Fiyat | Tutar | KDV | KDV Dahil | Kalan |')
print('|---|---|---|---|---|---:|---|---:|---:|---:|---:|---:|')

if not rows:
    print('| - | - | - | - | - | - | - | - | - | - | - | - |')
else:
    total = 0.0
    total_kdv = 0.0
    total_kdv_dahil = 0.0
    fatura_set = set()
    for r in rows:
        if r['evrak_no'] not in fatura_set:
            fatura_set.add(r['evrak_no'])
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['supplier']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['kdv_tutari'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
        total += float(r['amount'] or 0)
        total_kdv += float(r['kdv_tutari'] or 0)
        total_kdv_dahil += float(r['kdv_dahil'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | - | **{total:.2f}** | **{total_kdv:.2f}** | **{total_kdv_dahil:.2f}** | - |")
    print(f"\nToplam fatura: {len(fatura_set)}")
    print(f"Toplam kalem: {len(rows)}")
    print(f"Toplam KDV Hariç: {total:.2f} TL")
    print(f"Toplam KDV: {total_kdv:.2f} TL")
    print(f"Toplam KDV Dahil: {total_kdv_dahil:.2f} TL")

# Ürün bazlı toplam
print('\n## Ürün Bazlı Toplam')
prod_totals = defaultdict(float)
prod_qty = defaultdict(float)
for r in rows:
    key = (r['item_code'], r['item_name'], r['uom'] or '')
    prod_totals[key] += float(r['amount'] or 0)
    prod_qty[key] += float(r['qty'] or 0)

print('| Ürün Kodu | Ürün Adı | Birim | Toplam Miktar | Toplam Tutar |')
print('|---|---|---|---:|---:|')
for (code, name, uom), amount in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f"| {code} | {name} | {uom} | {prod_qty[(code, name, uom)]:.2f} | {amount:.2f} |")
