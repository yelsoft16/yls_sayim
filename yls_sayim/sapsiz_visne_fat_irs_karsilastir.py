import frappe

code = 'HMV 0002'

fat_rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.bill_no,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %s
    ORDER BY p.posting_date ASC, p.creation ASC, c.idx ASC
""", (code,), as_dict=True)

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
      AND pri.item_code = %s
    ORDER BY pr.posting_date ASC, pr.creation ASC, pri.idx ASC
""", (code,), as_dict=True)

print('## SAPSIZ VİŞNE FATURALARI')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---|---:|---:|---:|')

fat_total = 0.0
fat_total_amount = 0.0
for r in fat_rows:
    sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
    print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {r.bill_no or ''} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
    fat_total += float(r.qty or 0)
    fat_total_amount += float(r.amount or 0)
print(f"| **TOPLAM** | - | - | - | **{fat_total:.2f}** | - | **{fat_total_amount:.2f}** |")

print('\n## SAPSIZ VİŞNE İRSALİYELERİ')
print('| Tarih | Evrak No | Tedarikçi | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')

irs_total = 0.0
irs_total_amount = 0.0
for r in irs_rows:
    sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
    print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
    irs_total += float(r.qty or 0)
    irs_total_amount += float(r.amount or 0)
print(f"| **TOPLAM** | - | - | **{irs_total:.2f}** | - | **{irs_total_amount:.2f}** |")

print('\n## KARŞILAŞTIRMA')
print('| Kaynak | Miktar (kg) | Tutar |')
print('|---|---:|---:|')
print(f"| Fatura | {fat_total:.2f} | {fat_total_amount:.2f} |")
print(f"| İrsaliye | {irs_total:.2f} | {irs_total_amount:.2f} |")
fark_kg = irs_total - fat_total
fark_tl = irs_total_amount - fat_total_amount
print(f"| Fark (İrsaliye - Fatura) | {fark_kg:.2f} | {fark_tl:.2f} |")
print(f"| Ortalama birim fiyat (Fatura) | - | {fat_total_amount / fat_total:.2f} |")
print(f"| Ortalama birim fiyat (İrsaliye) | - | {irs_total_amount / irs_total:.2f} |")
