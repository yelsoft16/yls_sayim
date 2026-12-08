import frappe
from collections import defaultdict

# VİŞNE KONSERVESİ 5/1 KG ürünleri
konserve_codes = ('MMV 0001-1',)  # standart 5/1 (FURİKON hariç)

# 1) Owner'ı Furisan (veya ayse) olan tüm üretim belgeleri
se_list_furisan = frappe.db.sql("""
    SELECT se.name, se.posting_date, se.owner
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date >= '2026-07-01'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL
          AND item_code = 'MMV 0001-1'
      )
    ORDER BY se.posting_date
""", as_dict=True)

print('## ÜRETİM BELGELERİ (Tüm Owner\'lar)')
print('| Owner | Evrak Sayısı |')
print('|---|---:|')
owner_count = defaultdict(int)
for s in se_list_furisan:
    owner_count[s['owner']] += 1
for o, c in sorted(owner_count.items(), key=lambda x: -x[1]):
    print(f"| {o} | {c} |")

# 2) Owner'ı Furisan/Ayse olanların toplam kutu
se_furisan = [s for s in se_list_furisan if s['owner'] in ('ayse', 'Administrator', 'furisan@furisan.local', 'furisan.local')]
print(f'\n## Owner=ayse (Furisan) olan evraklar: {len(se_furisan)}')

total_kutu_furisan = 0.0
total_raw_furisan = 0.0
se_furisan_set = set()
for s in se_furisan:
    se_furisan_set.add(s['name'])

# Sadece furisan evraklardaki kutu
rows = frappe.db.sql("""
    SELECT sed.parent, sed.qty, sed.item_code
    FROM `tabStock Entry Detail` sed
    WHERE sed.parent IN %(names)s
      AND sed.t_warehouse IS NOT NULL
      AND sed.item_code = 'MMV 0001-1'
""", {"names": tuple(se_furisan_set) if se_furisan_set else ('',)}, as_dict=True)
for r in rows:
    total_kutu_furisan += float(r['qty'] or 0)

# Sadece furisan evraklardaki sapsız vişne
rows2 = frappe.db.sql("""
    SELECT sed.parent, sed.qty
    FROM `tabStock Entry Detail` sed
    WHERE sed.parent IN %(names)s
      AND sed.s_warehouse IS NOT NULL
      AND sed.item_code = 'HMV 0002'
""", {"names": tuple(se_furisan_set) if se_furisan_set else ('',)}, as_dict=True)
for r in rows2:
    total_raw_furisan += float(r['qty'] or 0)

# 3) Tüm evraklar (herhangi bir owner)
rows_all = frappe.db.sql("""
    SELECT sed.parent, sed.qty
    FROM `tabStock Entry Detail` sed
    WHERE sed.t_warehouse IS NOT NULL
      AND sed.item_code = 'MMV 0001-1'
      AND sed.parent IN (
        SELECT name FROM `tabStock Entry`
        WHERE docstatus = 1
          AND stock_entry_type = 'Manufacture'
          AND posting_date >= '2026-07-01'
      )
""", as_dict=True)
total_kutu_all = sum(float(r['qty'] or 0) for r in rows_all)

print(f'\n## ÖZET')
print(f'### Owner=ayse (Furisan) olan evraklar:')
print(f'- Evrak sayısı: {len(se_furisan)}')
print(f'- Toplam standart 5/1 kutu: {total_kutu_furisan:.2f}')
print(f'- Toplam sapsız vişne: {total_raw_furisan:.2f} kg')
if total_kutu_furisan:
    print(f'- Randıman: {total_raw_furisan / total_kutu_furisan:.4f} kg/kutu')

print(f'\n### TÜM evraklar (FURİKON hariç, tüm owner\'lar):')
print(f'- Toplam standart 5/1 kutu: {total_kutu_all:.2f}')

# Owner dağılımı detay
print(f'\n## OWNER DAĞILIMI')
for o, c in sorted(owner_count.items(), key=lambda x: -x[1]):
    print(f"- {o}: {c} evrak")
