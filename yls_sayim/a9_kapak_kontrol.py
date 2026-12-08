import frappe

fatura = 'ACC-PINV-2026-00372'

# Fatura genel bilgileri
print(f'## FATURA: {fatura}')
print()

# Kalemler
print('## KALEMLER')
rows = frappe.db.sql("""
    SELECT item_code, item_name, qty, uom, rate, amount, item_tax_rate
    FROM `tabPurchase Invoice Item`
    WHERE parent = %s
    ORDER BY idx
""", (fatura,), as_dict=True)

print('| Sıra | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat | Tutar |')
print('|---:|---|---|---:|---|---:|---:|')
for i, r in enumerate(rows, 1):
    print(f"| {i} | {r['item_code']} | {r['item_name']} | {float(r['qty']):.2f} | {r['uom'] or ''} | {float(r['rate']):.2f} | {float(r['amount']):.2f} |")

print()
print('## KDV KALEMLERİ')
tax_rows = frappe.db.sql("""
    SELECT account_head, description, rate, tax_amount
    FROM `tabPurchase Taxes and Charges`
    WHERE parent = %s
    ORDER BY idx
""", (fatura,), as_dict=True)
print('| Sıra | Hesap | Açıklama | Oran | Tutar |')
print('|---:|---|---|---:|---:|')
for i, r in enumerate(tax_rows, 1):
    print(f"| {i} | {r['account_head']} | {r['description']} | {float(r['rate']):.2f}% | {float(r['tax_amount']):.2f} |")

# Aynı tedarikçiden tüm A9 kutu alımları
print()
print('## SARTEN TEDARİKÇİSİNDEN A9 KUTU ALIMLARI')
all_rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.bill_no,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier = 'SARTEN AMBALAJ SANAYİ ve TİCARET ANONİM ŞİRKETİ'
      AND (c.item_code IN ('AMB 00040', 'AMB 0040', 'AMB 0057', 'AMB 0058')
           OR LOWER(c.item_name) LIKE '%a/9%' OR LOWER(c.item_name) LIKE '%a9%'
           OR LOWER(c.item_name) LIKE '%kolay açılır%'
           OR LOWER(c.item_name) LIKE '%kolay acilir%')
    ORDER BY p.posting_date
""", as_dict=True)
print('| Tarih | Evrak No | Ürün | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')
for r in all_rows:
    print(f"| {r['posting_date']} | {r['evrak_no']} | {r['item_name']} | {float(r['qty']):.2f} | {float(r['rate']):.2f} | {float(r['amount']):.2f} |")
