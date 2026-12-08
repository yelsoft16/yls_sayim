import frappe

code = 'HMK 0004'

print('## Purchase Invoice (Fatura) kontrolleri')

rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.docstatus,
        p.supplier,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %s
    ORDER BY p.posting_date DESC, p.creation DESC
""", (code,), as_dict=True)

print('| Evrak No | Tarih | Durum | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---|---:|---:|---:|')
if not rows:
    print('| - | - | - | - | - | - | - |')
else:
    for r in rows:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        durum = {0:'Taslak', 1:'Onaylı', 2:'İptal'}.get(r.docstatus, str(r.docstatus))
        print(f"| {r.evrak_no} | {r.posting_date} | {durum} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")

print('\n## Taslak / İptal faturalar (varsa)')
rows2 = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.docstatus,
        p.supplier,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus != 1
      AND c.item_code = %s
    ORDER BY p.posting_date DESC
""", (code,), as_dict=True)

if not rows2:
    print('Yok')
else:
    for r in rows2:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        durum = {0:'Taslak', 1:'Onaylı', 2:'İptal'}.get(r.docstatus, str(r.docstatus))
        print(f"  {r.evrak_no} | {r.posting_date} | {durum} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f}")

print('\n## İrsaliye → Fatura eşleşmesi (Purchase Invoice Item.purchase_receipt ile)')
irs = frappe.db.sql("""
    SELECT
        pri.name AS evrak_no,
        pri.posting_date,
        pri.supplier,
        prii.qty,
        prii.purchase_receipt
    FROM `tabPurchase Invoice` pri
    INNER JOIN `tabPurchase Invoice Item` prii ON prii.parent = pri.name
    WHERE pri.docstatus = 1
      AND prii.item_code = %s
    ORDER BY pri.posting_date DESC
""", (code,), as_dict=True)

print('| Evrak No | Tarih | Tedarikçi | Miktar | Purchase Receipt (İrsaliye) |')
print('|---|---|---|---:|---|')
if not irs:
    print('| - | - | - | - | - |')
else:
    for r in irs:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {r.evrak_no} | {r.posting_date} | {sup} | {float(r.qty or 0):.2f} | {r.purchase_receipt or ''} |")
