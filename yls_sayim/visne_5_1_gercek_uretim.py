import frappe
from collections import defaultdict

code = 'MMV 0001-1'

# Bugün itibariyle (28 Temmuz 2026 dahil) TÜM üretim belgeleri
rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        se.creation,
        sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date <= '2026-07-28'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
    ORDER BY se.posting_date, se.creation
""", (code,), as_dict=True)

print(f'## VİŞNE KONSERVESİ 5/1 Kg TNK (MMV 0001-1) - BUGÜNE KADAR TÜM ÜRETİM')
print(f'Bugün: 2026-07-28')
print(f'Toplam üretim evrağı: {len(rows)}')
print()

evrak_totals = defaultdict(float)
for r in rows:
    evrak_totals[r['evrak_no']] += float(r['qty'] or 0)

print('## EVRAK BAZINDA ÜRETİM')
print('| Tarih | Evrak No | Adet |')
print('|---|---|---:|')
for r in rows:
    print(f"| {r['posting_date']} | {r['evrak_no']} | {float(r['qty']):.0f} |")

total = sum(evrak_totals.values())
print(f'\n## TOPLAM ÜRETİM: {total:.0f} adet')
print(f'## EVRAK SAYISI: {len(evrak_totals)}')
