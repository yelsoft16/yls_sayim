import frappe
from collections import defaultdict

code = 'MMV 0001-1'

# Üretim belgelerini çek (Stock Entry - Manufacture)
rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        se.stock_entry_type,
        sed.qty,
        sed.t_warehouse
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
    ORDER BY se.posting_date, se.creation
""", (code,), as_dict=True)

print(f'## TÜM ÜRETİM EVRAKLARI - {code} (VİŞNE KONSERVESİ 5/1 Kg TNK)')
print(f'Toplam evrak: {len(rows)}')
print()

# Evrak bazında grupla
evrak_totals = defaultdict(float)
for r in rows:
    evrak_totals[r['evrak_no']] += float(r['qty'] or 0)

# Tarih bazında topla
day_totals = defaultdict(float)
for r in rows:
    day_totals[r['posting_date']] += float(r['qty'] or 0)

# Çıktı
print('## EVRAK BAZINDA ÜRETİM')
print('| Tarih | Evrak No | Adet |')
print('|---|---|---:|')
for tarih, evrak, qty in sorted([(r['posting_date'], r['evrak_no'], r['qty']) for r in rows], key=lambda x: (x[0], x[1])):
    print(f"| {tarih} | {evrak} | {float(qty):.0f} |")

print()
print('## GÜNLÜK TOPLAM ÜRETİM')
print('| Tarih | Adet |')
print('|---|---:|')
for tarih in sorted(day_totals.keys()):
    print(f"| {tarih} | {day_totals[tarih]:.0f} |")

print()
total = sum(evrak_totals.values())
print(f'## GENEL ÜRETİM TOPLAMI')
print(f'- Evrak sayısı: {len(evrak_totals)}')
print(f'- **Toplam üretim: {total:.0f} adet**')
print(f'- Fark: ERP\'deki 82.839 ile karşılaştırınca {82839 - total:.0f}')

# Hangi tarih hangi evrak kaç adet
print(f'\n## EVRAK ÖZETİ')
for evrak, qty in sorted(evrak_totals.items()):
    # Tarihi bul
    tarih = next((r['posting_date'] for r in rows if r['evrak_no'] == evrak), '')
    print(f"  {tarih} | {evrak} | {qty:.0f}")
