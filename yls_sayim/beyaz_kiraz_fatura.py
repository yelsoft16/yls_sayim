import frappe

# GÖL MEYVE SEBZE tedarikçisinden Beyaz Kiraz (HMK 0004) faturası var mı?
code = 'HMK 0004'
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
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %(c)s
    ORDER BY p.posting_date DESC, p.creation DESC
""", {"c": code}, as_dict=True)

print('# ==========================================')
print('# KİRAZ (BEYAZ) - HMK 0004 FATURALARI')
print('# ==========================================\n')

if not rows:
    print('Hiç fatura bulunamadı')
else:
    print('| Tarih | Evrak No | Tedarikçi | Bill No | Miktar | Birim | Birim Fiyat | Tutar | KDV Dahil |')
    print('|---|---|---|---|---:|---|---:|---:|---:|')
    total = 0.0
    for r in rows:
        sup = r['supplier']
        sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} ({sup_name}) | {r['bill_no'] or ''} | {float(r['qty'] or 0):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} |")
        total += float(r['amount'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | **{total:.2f}** | - |")

# İrsaliyeleri de karşılaştırmak için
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
      AND pri.item_code = %(c)s
    ORDER BY pr.posting_date DESC
""", {"c": code}, as_dict=True)

print('| Tarih | Evrak No | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')
total_irs = 0.0
for r in irs_rows:
    sup = r['supplier']
    sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
    print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} ({sup_name}) | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
    total_irs += float(r['qty'] or 0)
print(f"| **TOPLAM** | - | - | **{total_irs:.2f}** | - | - |")

print('\n## Özet')
if not rows and not irs_rows:
    print('KİRAZ (BEYAZ) için ne fatura ne irsaliye var')
elif not rows and irs_rows:
    print(f'⚠ {len(irs_rows)} irsaliye var ama FATURA YOK! Toplam {total_irs:.2f} kg')
else:
    print(f'{len(rows)} fatura ve {len(irs_rows)} irsaliye var')
