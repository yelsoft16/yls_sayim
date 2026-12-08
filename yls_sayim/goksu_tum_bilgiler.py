import frappe
from collections import defaultdict

# BEYTULLAH GÖKSU'nun tüm fatura ve irsaliyelerini getir
sup_codes = ('SB 0089',)

# Tedarikçi bilgisi
supplier = frappe.db.sql("""
    SELECT name, supplier_name
    FROM `tabSupplier`
    WHERE name IN %(codes)s
""", {"codes": sup_codes}, as_dict=True)
print('## TEDARİKÇİ BİLGİSİ')
for s in supplier:
    print(f"- {s['name']}: {s['supplier_name']}")

# 1) TÜM irsaliyeler (herhangi bir ürün)
print('\n## TÜM İRSALİYELER (Tüm ürünler)')
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pri.item_code, pri.item_name, pri.qty, pri.uom, pri.rate
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pr.supplier IN %(codes)s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", {"codes": sup_codes}, as_dict=True)
print(f'- İrsaliye sayısı: {len(irs_rows)}')
print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat |')
print('|---|---|---|---|---:|---|---:|')
for r in irs_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} | {r['item_name']} | {float(r['qty']):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} |")

# Ürün bazlı toplam
print('\n## ÜRÜN BAZLI İRSALİYE TOPLAMI')
prod_totals = defaultdict(float)
for r in irs_rows:
    key = (r['item_code'], r['item_name'], r['uom'] or '')
    prod_totals[key] += float(r['qty'] or 0)
print('| Ürün Kodu | Ürün Adı | Birim | Toplam |')
print('|---|---|---|---:|')
for (code, name, uom), total in sorted(prod_totals.items(), key=lambda x: -x[1]):
    print(f"| {code} | {name} | {uom} | {total:.2f} |")

# 2) TÜM faturalar (herhangi bir ürün)
print('\n## TÜM FATURALAR (Tüm ürünler)')
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.bill_no, p.bill_date, c.item_code, c.item_name, c.qty, c.uom, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier IN %(codes)s
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY p.posting_date
""", {"codes": sup_codes}, as_dict=True)
print(f'- Fatura sayısı: {len(fat_rows)}')
if fat_rows:
    print('| Tarih | Evrak No | Bill No | Ürün | Miktar | Birim | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---:|---|---:|---:|')
    for r in fat_rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty']):.2f} | {r['uom'] or ''} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
else:
    print('Fatura YOK')

# 3) Tedarikçinin tüm item'ları
print('\n## TEDARİKÇİDEN GELEN TÜM ÜRÜNLER (fatura + irsaliye)')
all_items = set()
for r in irs_rows:
    all_items.add((r['item_code'], r['item_name'], r['uom'] or ''))
for r in fat_rows:
    all_items.add((r['item_code'], r['item_name'], r['uom'] or ''))
print('| Ürün Kodu | Ürün Adı | Birim |')
print('|---|---|---|')
for code, name, uom in sorted(all_items):
    print(f"| {code} | {name} | {uom} |")

# 4) Mevcut stok bakiyesi
print('\n## STOK BAKİYESİ (Tüm ürünler)')
for code, name, uom in sorted(all_items):
    bal = frappe.db.sql("""
        SELECT qty_after_transaction
        FROM `tabStock Ledger Entry`
        WHERE item_code = %s
          AND docstatus = 1
          AND is_cancelled = 0
        ORDER BY posting_date DESC, posting_time DESC, creation DESC
        LIMIT 1
    """, (code,), as_dict=True)
    if bal:
        print(f"- {code} ({name}): {float(bal[0]['qty_after_transaction']):.2f} {uom}")
    else:
        print(f"- {code} ({name}): stok hareketi yok")
