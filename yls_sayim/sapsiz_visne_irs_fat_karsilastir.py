import frappe
from collections import defaultdict

code = 'HMV 0002'

# İrsaliyeler
irs_raw = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pri.qty, pri.rate, pri.amount, pri.uom
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %(c)s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date, pr.creation
""", {"c": code}, as_dict=True)

# Tekilleştirme (aynı evrak birden fazla satıra sahip)
seen = set()
irs_rows = []
for r in irs_raw:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    if float(r['qty'] or 0) > 50000:  # veri hatası filtresi
        continue
    irs_rows.append(r)

# Faturalar
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.bill_no, p.bill_date, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %(c)s
    ORDER BY p.posting_date, p.bill_date
""", {"c": code}, as_dict=True)

print('# ==========================================')
print('# SAPSIZ VİŞNE: İRSALİYE vs FATURA KARŞILAŞTIRMA')
print('# ==========================================')

print('\n## 1. İRSALİYELER (Purchase Receipt)')
print('| Tarih | Evrak No | Tedarikçi | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')
irs_total_qty = 0.0
irs_total_amount = 0.0
for r in irs_rows:
    sup = frappe.db.get_value('Supplier', r['supplier'], 'supplier_name') or r['supplier']
    print(f"| {r['posting_date']} | {r['name']} | {sup} | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
    irs_total_qty += float(r['qty'] or 0)
    irs_total_amount += float(r['amount'] or 0)
print(f"| **TOPLAM** | - | - | **{irs_total_qty:.2f}** | - | **{irs_total_amount:.2f}** |")
print(f'İrsaliye sayısı: {len(irs_rows)}')

print('\n## 2. FATURALAR (Purchase Invoice)')
print('| Tarih | Evrak No | Tedarikçi | Bill No | Bill Date | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---:|---:|---:|')
fat_total_qty = 0.0
fat_total_amount = 0.0
for r in fat_rows:
    sup = frappe.db.get_value('Supplier', r['supplier'], 'supplier_name') or r['supplier']
    print(f"| {r['posting_date']} | {r['name']} | {sup} | {r['bill_no'] or ''} | {r['bill_date'] or ''} | {float(r['qty'] or 0):.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
    fat_total_qty += float(r['qty'] or 0)
    fat_total_amount += float(r['amount'] or 0)
print(f"| **TOPLAM** | - | - | - | - | **{fat_total_qty:.2f}** | - | **{fat_total_amount:.2f}** |")
print(f'Fatura sayısı: {len(fat_rows)}')

print('\n## 3. KARŞILAŞTIRMA')
print('| Kaynak | Miktar (kg) | Tutar | Ortalama Birim Fiyat |')
print('|---|---:|---:|---:|')
irs_avg = irs_total_amount / irs_total_qty if irs_total_qty else 0
fat_avg = fat_total_amount / fat_total_qty if fat_total_qty else 0
print(f"| İrsaliye (Purchase Receipt) | {irs_total_qty:.2f} | {irs_total_amount:.2f} | {irs_avg:.2f} |")
print(f"| Fatura (Purchase Invoice) | {fat_total_qty:.2f} | {fat_total_amount:.2f} | {fat_avg:.2f} |")
print(f"| **Fark (İrsaliye - Fatura)** | **{irs_total_qty - fat_total_qty:.2f}** | **{irs_total_amount - fat_total_amount:.2f}** | - |")

# İrsaliye-Fatura eşleşmesi
print('\n## 4. İRSALİYE → FATURA EŞLEŞMESİ (Purchase Invoice Item.purchase_receipt)')
eslesme = frappe.db.sql("""
    SELECT pri.name, pri.posting_date, pri.supplier, prii.qty, prii.purchase_receipt
    FROM `tabPurchase Invoice` pri
    INNER JOIN `tabPurchase Invoice Item` prii ON prii.parent = pri.name
    WHERE pri.docstatus = 1 AND prii.item_code = %(c)s
    ORDER BY pri.posting_date
""", {"c": code}, as_dict=True)

if eslesme:
    for r in eslesme:
        sup = frappe.db.get_value('Supplier', r['supplier'], 'supplier_name') or r['supplier']
        print(f"  {r['posting_date']} | {r['name']} | {sup} | {float(r['qty'] or 0):.2f} kg | eşleşen irsaliye: {r['purchase_receipt'] or '(yok)'}")
else:
    print('Eşleşme bulunamadı')

# Eşleşmemiş irsaliyeler
eslesen_irs = {r['purchase_receipt'] for r in eslesme if r['purchase_receipt']}
print('\n## 5. EŞLEŞMEMİŞ İRSALİYELER (henüz faturası kesilmemiş)')
print('| İrsaliye No | Tarih | Tedarikçi | Miktar (kg) |')
print('|---|---|---|---:|')
for r in irs_rows:
    if r['name'] not in eslesen_irs:
        sup = frappe.db.get_value('Supplier', r['supplier'], 'supplier_name') or r['supplier']
        print(f"| {r['name']} | {r['posting_date']} | {sup} | {float(r['qty'] or 0):.2f} |")
