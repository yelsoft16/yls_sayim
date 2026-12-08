import frappe
from collections import defaultdict

today = '2026-07-13'

rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date AS tarih,
        se.owner AS evrak_owner,
        sed.item_code,
        sed.item_name,
        sed.qty,
        sed.uom,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date = %(today)s
    ORDER BY se.creation ASC, se.name ASC, sed.idx ASC
""", {"today": today}, as_dict=True)

# Ürün adında "vişne konservesi 5/1" geçen ve t_warehouse dolu olanlar
def norm(s):
    return (s or '').lower().replace('ı', 'i').replace('i̇', 'i').replace('ş', 's').replace('ö', 'o').replace('ü', 'u').replace('ğ', 'g').replace('ç', 'c')

print('| Evrak No | İsim | Ürün Kodu | Ürün Adı | Adet | Birim |')
print('|---|---|---|---|---:|---|')

by_product = defaultdict(float)
grand_total = 0.0
found_any = False
for r in rows:
    nm = norm(r.item_name)
    if r.t_warehouse and 'visne konservesi' in nm:
        qty = float(r.qty or 0)
        by_product[(r.item_code, r.item_name, r.uom or '')] += qty
        grand_total += qty
        found_any = True
        owner = r.evrak_owner or ''
        isim = owner.split('@')[0] if '@' in owner else (owner or 'FURISAN')
        print(f"| {r.evrak_no} | {isim} | {r.item_code} | {r.item_name} | {qty:.2f} | {r.uom or ''} |")

if not found_any:
    print('| - | - | - | Bugün vişne konservesi 5/1 üretilmedi | - | - |')

print('\n## Ürün bazlı toplam')
print('| Ürün Kodu | Ürün Adı | Birim | Toplam Adet |')
print('|---|---|---|---:|')
for (code, name, uom), qty in sorted(by_product.items(), key=lambda x: (-x[1], x[0][1])):
    print(f'| {code} | {name} | {uom} | {qty:.2f} |')

print(f'\nBugün ({today}) toplam vişne konservesi 5/1 üretim: {grand_total:.2f} adet')
