import frappe

codes = ('MMV 0001-1', 'MMV 0007', 'MMV 0001')

rows = frappe.db.sql("""
    SELECT
        si.name AS evrak_no,
        si.posting_date,
        si.customer,
        si.customer_name,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabSales Invoice` si
    INNER JOIN `tabSales Invoice Item` c ON c.parent = si.name
    WHERE si.docstatus = 1
      AND c.item_code IN %(codes)s
      AND si.posting_date >= '2026-07-13'
    ORDER BY si.posting_date ASC, si.creation ASC, c.idx ASC
""", {"codes": codes}, as_dict=True)

print('| Tarih | Evrak No | Müşteri | Müşteri Adı | Ürün Kodu | Ürün Adı | Adet | Birim | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---|---:|---|---:|---:|')

if not rows:
    print('| - | - | - | - | - | - | - | - | - | - |')
else:
    total_qty = 0.0
    total_amount = 0.0
    for r in rows:
        print(f"| {r.posting_date} | {r.evrak_no} | {r.customer} | {r.customer_name or ''} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | {r.uom or ''} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
        total_qty += float(r.qty or 0)
        total_amount += float(r.amount or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | **{total_qty:.2f}** | - | - | **{total_amount:.2f}** |")

    print(f"\nBulunan satış faturası: {len({r['evrak_no'] for r in rows})}")
    print(f"Bulunan kalem: {len(rows)}")
