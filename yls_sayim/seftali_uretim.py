import frappe
from collections import defaultdict

# Şeftali item'larını bul
items = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%seftali%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%seft%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%seft%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%peach%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%şeftali%'
""", as_dict=True)

print('## ŞEFTALİ ÜRÜNLERİ')
print('| Ürün Kodu - Ürün Adı | Stok Birimi |')
print('|---|---|')
for it in items:
    print(f"| {it['name']} - {it['item_name']} | {it['stock_uom'] or ''} |")

if not items:
    print('\nŞeftali ürünü bulunamadı')
    raise SystemExit

# Şeftali kodlarını al
seftali_codes = tuple(it['name'] for it in items)

# Üretim belgeleri (Manufacture)
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code IN %(codes)s
      )
    ORDER BY se.posting_date
""", {"codes": seftali_codes if seftali_codes else ('',)}, as_dict=True)

print(f'\n## TOPLAM ÜRETİM EVRAKLARI: {len(se_list)}')

# Ürün bazlı toplam
prod_totals = defaultdict(float)
prod_count = defaultdict(int)

if se_list:
    rows = frappe.db.sql("""
        SELECT
            se.name AS evrak_no,
            se.posting_date,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.uom
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sed.t_warehouse IS NOT NULL
          AND sed.item_code IN %(codes)s
        ORDER BY se.posting_date, sed.item_code
    """, {"codes": seftali_codes}, as_dict=True)

    print('\n## EVRAK BAZINDA DETAY')
    print('| Tarih | Evrak No | Ürün Kodu - Ürün Adı | Miktar | Birim |')
    print('|---|---|---|---:|---|')
    for r in rows:
        print(f"| {r['posting_date']} | {r['evrak_no']} | {r['item_code']} - {r['item_name']} | {float(r['qty'] or 0):,.2f} | {r['uom'] or ''} |")
        prod_totals[(r['item_code'], r['item_name'], r['uom'] or '')] += float(r['qty'] or 0)
        prod_count[(r['item_code'], r['item_name'], r['uom'] or '')] += 1

    print('\n## ÜRÜN BAZLI TOPLAM ÜRETİM')
    print('| Ürün Kodu - Ürün Adı | Birim | Toplam Miktar | Evrak Sayısı |')
    print('|---|---|---:|---:|')
    for (code, name, uom), total in sorted(prod_totals.items(), key=lambda x: -x[1]):
        print(f"| {code} - {name} | {uom} | {total:,.2f} | {prod_count[(code, name, uom)]} |")
else:
    print('Şeftali üretimi yok')

# Şeftali hammaddesi
print('\n## ŞEFTALİ HAMMADDE ALIMLARI')
seftali_raw = frappe.db.sql("""
    SELECT code FROM `tabItem`
    WHERE LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%seftali%'
       OR LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(COALESCE(item_name, ''), 'ı', 'i'), 'İ', 'i'), 'ş', 's'), 'ö', 'o'), 'ü', 'u'), 'ğ', 'g')) LIKE '%peach%'
""", as_dict=True)

raw_codes = [r['code'] for r in seftali_raw]

# İrsaliyeler
if raw_codes:
    irs_rows = frappe.db.sql("""
        SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.item_code, pri.item_name, pri.qty, pri.uom
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pri.item_code IN %(codes)s
          AND pr.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        ORDER BY pr.posting_date
    """, {"codes": tuple(raw_codes)}, as_dict=True)

    if irs_rows:
        print('| Tarih | Evrak No | Tedarikçi | Ürün | Miktar | Birim |')
        print('|---|---|---|---|---:|---|')
        seen = set()
        for r in irs_rows:
            if r['name'] in seen:
                continue
            seen.add(r['name'])
            print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_name']} | {float(r['qty'] or 0):,.2f} | {r['uom'] or ''} |")
        total_irs = sum(float(r['qty'] or 0) for r in irs_rows)
        print(f'\n- Toplam irsaliye: {len(seen)} evrak, {total_irs:,.2f} kg')

# Faturalar
if raw_codes:
    fat_rows = frappe.db.sql("""
        SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.item_code, c.item_name, c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND c.item_code IN %(codes)s
          AND p.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        ORDER BY p.posting_date
    """, {"codes": tuple(raw_codes)}, as_dict=True)

    if fat_rows:
        print('\n## ŞEFTALİ FATURALARI')
        print('| Tarih | Evrak No | Tedarikçi | Bill No | Ürün | Miktar | Birim Fiyat | Tutar |')
        print('|---|---|---|---|---|---:|---:|---:|')
        total_fat_qty = 0.0
        total_fat_amount = 0.0
        seen = set()
        for r in fat_rows:
            if r['name'] in seen:
                continue
            seen.add(r['name'])
            total_fat_qty += float(r['qty'] or 0)
            total_fat_amount += float(r['amount'] or 0)
            print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['bill_no'] or ''} | {r['item_name']} | {float(r['qty'] or 0):,.2f} | {float(r['rate'] or 0):.2f} | {float(r['amount'] or 0):.2f} |")
        print(f"\n- **Toplam fatura: {len(seen)} fatura, {total_fat_qty:,.2f} kg, {total_fat_amount:,.2f} TL**")
