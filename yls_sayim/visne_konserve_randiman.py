import frappe
from collections import defaultdict

raw_code = 'HMV 0002'  # sapsız vişne
konserve_codes = ('MMV 0001-1',)  # sadece standart 5/1 konservesi (FURİKON hariç)

# 1) İrsaliye toplam kg (sapsız vişne)
irs_raw = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pri.qty
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", (raw_code,), as_dict=True)

# Tekilleştirme (aynı evrak birden fazla satıra sahip) + veri hatası filtresi
seen = set()
irs_rows = []
for r in irs_raw:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    qty = float(r['qty'] or 0)
    if qty > 50000:  # veri hatası filtresi
        continue
    irs_rows.append(r)
irs_total = sum(float(r['qty'] or 0) for r in irs_rows)
print(f'## İRSALİYE TOPLAMI (1-31 Temmuz)')
print(f'- İrsaliye sayısı: {len(irs_rows)}')
print(f'- Toplam sapsız vişne: {irs_total:.2f} kg')

# 2) Üretilen standart vişne 5/1 (MMV 0001-1) toplam kutu
finished_rows = frappe.db.sql("""
    SELECT
        se.name AS evrak_no,
        se.posting_date,
        sed.item_code,
        sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND sed.t_warehouse IS NOT NULL
      AND sed.item_code IN %(codes)s
    ORDER BY se.posting_date
""", {"codes": konserve_codes}, as_dict=True)

kutu_total = sum(float(r['qty'] or 0) for r in finished_rows)
evrak_set = set(r['evrak_no'] for r in finished_rows)
print(f'\n## ÜRETİLEN STANDART VİŞNE 5/1 (MMV 0001-1, FURİKON hariç)')
print(f'- Evrak sayısı: {len(evrak_set)}')
print(f'- Toplam kutu: {kutu_total:.2f}')

# 3) Randıman hesabı
if kutu_total > 0:
    randiman = irs_total / kutu_total
    print(f'\n## RANDIMAN')
    print(f'- **Sapsız vişne (irsaliye) / Üretilen kutu = {irs_total:.2f} / {kutu_total:.2f}**')
    print(f'- **Randıman: {randiman:.4f} kg/kutu**')
else:
    print('Üretim yok')
    raise SystemExit

# 4) Evrak bazında randıman
print(f'\n## EVRAK BAZINDA RANDIMAN')
print('| Tarih | Evrak No | Sapsız Vişne (kg) | 5/1 Kutu | Randıman (kg/kutu) |')
print('|---|---|---:|---:|---:|')

raw_by_evrak = defaultdict(float)
for r in finished_rows:
    items = frappe.db.sql("""
        SELECT item_code, qty
        FROM `tabStock Entry Detail`
        WHERE parent = %s AND s_warehouse IS NOT NULL
    """, (r['evrak_no'],), as_dict=True)
    for it in items:
        if it['item_code'] == raw_code:
            raw_by_evrak[r['evrak_no']] += float(it['qty'] or 0)

kutu_by_evrak = defaultdict(float)
for r in finished_rows:
    kutu_by_evrak[r['evrak_no']] += float(r['qty'] or 0)

unique_evraklar = sorted(set((r['posting_date'], r['evrak_no']) for r in finished_rows))
total_raw_in_evrak = 0.0
total_kutu_in_evrak = 0.0
for tarih, evrak in unique_evraklar:
    raw = raw_by_evrak.get(evrak, 0.0)
    kutu = kutu_by_evrak.get(evrak, 0.0)
    rand = (raw / kutu) if kutu else 0
    total_raw_in_evrak += raw
    total_kutu_in_evrak += kutu
    print(f"| {tarih} | {evrak} | {raw:.2f} | {kutu:.2f} | {rand:.4f} |")

print(f"| **TOPLAM** | - | **{total_raw_in_evrak:.2f}** | **{total_kutu_in_evrak:.2f}** | **{(total_raw_in_evrak / total_kutu_in_evrak):.4f}** |")

print(f'\n## KARŞILAŞTIRMA')
print('| Yöntem | Sapsız Vişne (kg) | 5/1 Kutu | Randıman |')
print('|---|---:|---:|---:|')
print(f"| İrsaliye toplamı / Üretim toplamı | {irs_total:.2f} | {kutu_total:.2f} | {irs_total / kutu_total:.4f} |")
print(f"| Üretim belgelerindeki girdi toplamı | {total_raw_in_evrak:.2f} | {total_kutu_in_evrak:.2f} | {total_raw_in_evrak / total_kutu_in_evrak:.4f} |")
