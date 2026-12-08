import frappe

suppliers = frappe.db.sql("""
    SELECT name, supplier_name
    FROM `tabSupplier`
    WHERE LOWER(supplier_name) LIKE '%vodafone%'
       OR LOWER(name) LIKE '%vodafone%'
    ORDER BY supplier_name
""", as_dict=True)

if not suppliers:
    print('Vodafone tedarikçisi bulunamadı')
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
        p.grand_total,
        p.currency,
        p.outstanding_amount,
        c.item_code,
        c.item_name,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier IN %(codes)s
    ORDER BY p.posting_date DESC, p.creation DESC
""", {"codes": sup_codes}, as_dict=True)

print('\n| Tarih | Evrak No | Tedarikçi | Bill No | Ürün/Hizmet | Miktar | Birim Fiyat | Tutar | Para Birimi | Kalan |')
print('|---|---|---|---|---|---:|---:|---:|---|---:|')

if not rows:
    print('| - | - | - | - | - | - | - | - | - | - |')
else:
    total = 0.0
    fatura_set = set()
    for r in rows:
        if r['evrak_no'] not in fatura_set:
            fatura_set.add(r['evrak_no'])
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['supplier']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} | {r['currency'] or 'TRY'} | {float(r['outstanding_amount'] or 0):.2f} |")
        total += float(r['amount'] or 0)
    print(f"| **TOPLAM** | - | - | - | - | - | - | **{total:.2f}** | - | - |")
    print(f"\nToplam fatura sayısı: {len(fatura_set)}")
    print(f"Toplam kalem sayısı: {len(rows)}")
