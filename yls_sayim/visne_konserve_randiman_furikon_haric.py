import frappe
from collections import defaultdict

raw_code = 'HMV 0002'      # sapsız vişne
furikon_code = 'MMV 0007'   # FURİKON 5/1
standart_code = 'MMV 0001-1'  # standart 5/1

# 1) Sadece MMV 0001-1 (standart) üretim evrakları — FURİKON (MMV 0007) çıkarılmış
se_list = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL
          AND item_code = %s
      )
      AND se.name NOT IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL
          AND item_code = %s
      )
    ORDER BY se.posting_date
""", (standart_code, furikon_code), as_dict=True)

print('## SADECE STANDART VİŞNE 5/1 ÜRETEN EVRAKLAR (FURİKON hariç)')
print(f'- Evrak sayısı: {len(se_list)}')

# 2) Her evraktaki sapsız vişne girdisi ve standart 5/1 çıktısı
raw_by_evrak = defaultdict(float)
kutu_by_evrak = defaultdict(float)

for s in se_list:
    items = frappe.db.sql("""
        SELECT item_code, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)
    for r in items:
        if r['item_code'] == raw_code and r['s_warehouse']:
            raw_by_evrak[s['name']] += float(r['qty'] or 0)
        if r['item_code'] == standart_code and r['t_warehouse']:
            kutu_by_evrak[s['name']] += float(r['qty'] or 0)

total_raw = sum(raw_by_evrak.values())
total_kutu = sum(kutu_by_evrak.values())

print(f'- Toplam sapsız vişne: {total_raw:.2f} kg')
print(f'- Toplam standart 5/1 kutu: {total_kutu:.2f}')
if total_kutu > 0:
    randiman = total_raw / total_kutu
    print(f'- **Randıman: {randiman:.4f} kg/kutu**')

# 3) İrsaliye toplamı (1-31 Temmuz, çift kayıt temizlenmiş, veri hatası filtreli)
irs_raw = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pri.qty
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", (raw_code,), as_dict=True)
seen = set()
irs_rows = []
for r in irs_raw:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    if float(r['qty'] or 0) > 50000:
        continue
    irs_rows.append(r)
irs_total = sum(float(r['qty'] or 0) for r in irs_rows)
print(f'\n- İrsaliye toplamı: {irs_total:.2f} kg')

print('\n## EVRAK BAZINDA RANDIMAN')
print('| Tarih | Evrak No | Sapsız Vişne (kg) | Standart 5/1 (kutu) | Randıman (kg/kutu) |')
print('|---|---|---:|---:|---:|')
for s in se_list:
    raw = raw_by_evrak.get(s['name'], 0.0)
    kutu = kutu_by_evrak.get(s['name'], 0.0)
    rand = (raw / kutu) if kutu else 0
    print(f"| {s['posting_date']} | {s['name']} | {raw:.2f} | {kutu:.2f} | {rand:.4f} |")

print('\n## ÖZET')
print(f'- Toplam evrak: {len(se_list)}')
print(f'- Toplam sapsız vişne: {total_raw:.2f} kg')
print(f'- Toplam standart 5/1 kutu: {total_kutu:.2f}')
print(f'- **Randıman (ürün belge girdisi): {total_raw / total_kutu:.4f} kg/kutu**' if total_kutu else '')
if irs_total:
    print(f'- Randıman (irsaliye toplamı): {irs_total / total_kutu:.4f} kg/kutu')
    print(f'- Fark (irsaliye - üretim belge): {irs_total - total_raw:.2f} kg')
