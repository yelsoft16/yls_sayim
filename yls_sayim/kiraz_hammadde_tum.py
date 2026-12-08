import frappe

# Kiraz hammaddesi: kuru kiraz, dondurulmuş kiraz, çekirdekli/çekirdeksiz kiraz, glase kiraz vs.
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(item_name) LIKE %(q1)s
       OR LOWER(item_name) LIKE %(q2)s
       OR LOWER(item_name) LIKE %(q3)s
       OR LOWER(item_name) LIKE %(q4)s
       OR LOWER(name) LIKE %(q1)s
       OR LOWER(name) LIKE %(q2)s
    ORDER BY name
""", {
    'q1': '%kiraz%',
    'q2': '%cherry%',
    'q3': '%glase kiraz%',
    'q4': '%vişne kiraz%',
}, as_dict=True)

def norm(s):
    return (s or '').lower().replace('ı', 'i').replace('i̇', 'i').replace('ş', 's').replace('ö', 'o').replace('ü', 'u').replace('ğ', 'g').replace('ç', 'c')

# Hammadde olanları (konservesi / şekerleme / kutu / dolgu hariç)
def is_hammadde(name):
    nm = norm(name)
    for ex in ['konservesi', 'sekerleme', 'şekerleme', 'kutu', 'teneke', 'dolgu', 'ambalaj', 'kova', 'koli', 'solusyon', 'sirup', 'surup', 'püre', 'pure', 'meyve', 'reçel', 'recel', 'pekm']:
        if ex in nm:
            return False
    return True

hammaddeler = [it for it in items if is_hammadde(it.item_name) or is_hammadde(it.name)]
print('| Ürün Kodu | Ürün Adı | Stok Birimi |')
print('|---|---|---|')
for it in hammaddeler:
    print(f'| {it.name} | {it.item_name} | {it.stock_uom or ""} |')

codes = [it['name'] for it in hammaddeler]
if not codes:
    print('\nKiraz hammaddesi bulunamadı.')
    raise SystemExit

print('\n## Purchase Invoice (Fatura) alımları')
rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code IN %(codes)s
    ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
""", {"codes": tuple(codes)}, as_dict=True)

print('| Tarih | Evrak No | Tedarikçi | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---:|---|---:|---:|')

if not rows:
    print('| - | Kayıt yok | - | - | - | - | - | - | - |')
else:
    for r in rows:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | {r.uom or ''} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")

print('\n## Purchase Receipt (İrsaliye) alımları')
rows2 = frappe.db.sql("""
    SELECT
        pr.name AS evrak_no,
        pr.posting_date,
        pr.supplier,
        c.item_code,
        c.item_name,
        c.qty,
        c.uom,
        c.rate,
        c.amount
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` c ON c.parent = pr.name
    WHERE pr.docstatus = 1
      AND c.item_code IN %(codes)s
    ORDER BY pr.posting_date DESC, pr.creation DESC, c.idx DESC
""", {"codes": tuple(codes)}, as_dict=True)

print('| Tarih | Evrak No | Tedarikçi | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat | Tutar |')
print('|---|---|---|---|---|---:|---|---:|---:|')

if not rows2:
    print('| - | Kayıt yok | - | - | - | - | - | - | - |')
else:
    for r in rows2:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | {r.uom or ''} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")

# Özet
fat_total = sum(float(r.qty or 0) for r in rows)
irs_total = sum(float(r.qty or 0) for r in rows2)
print(f'\nFaturaya göre toplam: {fat_total:.2f}')
print(f'İrsaliyeye göre toplam: {irs_total:.2f}')
