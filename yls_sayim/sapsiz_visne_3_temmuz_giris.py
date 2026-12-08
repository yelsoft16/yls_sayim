import frappe

target = '2026-07-03'
code = 'HMV 0002'

print('## 3 Temmuz Purchase Invoice girişleri')
rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.bill_no,
        p.bill_date,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %s
      AND p.posting_date = %s
    ORDER BY p.creation ASC, c.idx ASC
""", (code, target), as_dict=True)

print('| Evrak No | Tedarikçi | Bill No | Bill Date | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|---:|')
total = 0.0
for r in rows:
    sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
    print(f"| {r.evrak_no} | {sup} | {r.bill_no or ''} | {r.bill_date or ''} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
    total += float(r.qty or 0)
print(f'| **TOPLAM** | - | - | - | **{total:.2f}** | - | - |')

if not rows:
    print('Purchase Invoice kaydı yok')

print('\n## 3 Temmuz Purchase Receipt girişleri')
rows2 = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Receipt` p
    INNER JOIN `tabPurchase Receipt Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %s
      AND p.posting_date = %s
    ORDER BY p.creation ASC, c.idx ASC
""", (code, target), as_dict=True)

print('| Evrak No | Tedarikçi | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---:|---:|---:|')
total2 = 0.0
for r in rows2:
    sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
    print(f"| {r.evrak_no} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
    total2 += float(r.qty or 0)
print(f'| **TOPLAM** | - | **{total2:.2f}** | - | - |')

if not rows2:
    print('Purchase Receipt kaydı yok')

print('\n## 3 Temmuz Material Receipt (Stok Fişi)')
rows3 = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        sed.qty,
        sed.basic_rate,
        sed.basic_amount,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND sed.item_code = %s
      AND se.posting_date = %s
      AND se.stock_entry_type = 'Material Receipt'
    ORDER BY se.creation ASC, sed.idx ASC
""", (code, target), as_dict=True)

print('| Evrak No | T Ambar | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---:|---:|---:|')
total3 = 0.0
for r in rows3:
    print(f"| {r.evrak_no} | {r.t_warehouse or ''} | {float(r.qty or 0):.2f} | {float(r.basic_rate or 0):.2f} | {float(r.basic_amount or 0):.2f} |")
    total3 += float(r.qty or 0)
print(f'| **TOPLAM** | - | **{total3:.2f}** | - | - |')

if not rows3:
    print('Material Receipt kaydı yok')

print(f'\n## GENEL')
print(f'- Purchase Invoice: {total:.2f} kg')
print(f'- Purchase Receipt: {total2:.2f} kg')
print(f'- Material Receipt: {total3:.2f} kg')
print(f'- 3 Temmuz toplam giriş: **{total + total2 + total3:.2f} kg**')
