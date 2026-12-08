import frappe
from collections import defaultdict

# Üretim evrakları (1-31 Temmuz 2026)
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code IN ('MMV 0001-1', 'MMV 0007')
      )
    ORDER BY se.posting_date
""", as_dict=True)

print(f'## TOPLAM ÜRETİM EVRAKLARI: {len(se_list)}')

# Ürün bazlı toplam
prod_totals = defaultdict(lambda: {'qty': 0.0, 'count': 0})
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty
        FROM `tabStock Entry Detail`
        WHERE parent = %s
          AND t_warehouse IS NOT NULL
          AND item_code IN ('MMV 0001-1', 'MMV 0007')
    """, (s['name'],), as_dict=True)
    for it in items:
        prod_totals[(it['item_code'], it['item_name'])]['qty'] += float(it['qty'] or 0)
        prod_totals[(it['item_code'], it['item_name'])]['count'] += 1

print('\n## ÜRÜN BAZLI TOPLAM ÜRETİM (1-31 Temmuz 2026)')
print('| Ürün Kodu - Ürün Adı | Toplam (ADET) | Evrak |')
print('|---|---:|---:|')
for (code, name), data in sorted(prod_totals.items(), key=lambda x: -x[1]['qty']):
    print(f"| {code} - {name} | {data['qty']:,.0f} | {data['count']} |")

# Evrak bazında detay
print('\n## EVRAK BAZINDA DETAY')
print('| Tarih | Evrak No | MMV 0001-1 (5/1) | MMV 0007 (FURİKON) |')
print('|---|---|---:|---:|')
for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, qty
        FROM `tabStock Entry Detail`
        WHERE parent = %s
          AND t_warehouse IS NOT NULL
          AND item_code IN ('MMV 0001-1', 'MMV 0007')
    """, (s['name'],), as_dict=True)
    k5_1 = sum(float(r['qty'] or 0) for r in items if r['item_code'] == 'MMV 0001-1')
    furikon = sum(float(r['qty'] or 0) for r in items if r['item_code'] == 'MMV 0007')
    print(f"| {s['posting_date']} | {s['name']} | {k5_1:.0f} | {furikon:.0f} |")

# Genel toplam
total_5_1 = prod_totals[('MMV 0001-1', 'VİŞNE KONSERVESİ 5/1 Kg TNK')]['qty']
total_furikon = prod_totals[('MMV 0007', 'VİŞNE KONSERVESİ 5/1 Kg ( FURİKON )')]['qty']
print(f'\n## GENEL TOPLAM')
print(f'- **MMV 0001-1 - VİŞNE KONSERVESİ 5/1 Kg TNK: {total_5_1:,.0f} adet**')
print(f'- **MMV 0007 - VİŞNE KONSERVESİ 5/1 Kg (FURİKON): {total_furikon:,.0f} adet**')
print(f'- Toplam 5/1 kutu: {total_5_1 + total_furikon:,.0f}')
