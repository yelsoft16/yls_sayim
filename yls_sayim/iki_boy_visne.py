import frappe
from collections import defaultdict

code = 'YMV 0002'  # 2. BOY VİŞNE

# 1) Ürün bilgisi
item = frappe.db.sql("""
    SELECT name, item_name, stock_uom
    FROM `tabItem`
    WHERE name = %s
""", (code,), as_dict=True)
print('## ÜRÜN BİLGİSİ')
if item:
    print(f"- Ürün Kodu: {item[0]['name']}")
    print(f"- Ürün Adı: {item[0]['item_name']}")
    print(f"- Stok Birimi: {item[0]['stock_uom']}")

# 2) Tüm üretim evrakları
print('\n## TÜM ÜRETİM EVRAKLARI (Manufacture)')
uretim = frappe.db.sql("""
    SELECT se.name, se.posting_date, sed.qty
    FROM `tabStock Entry` se
    INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND sed.item_code = %s
      AND sed.t_warehouse IS NOT NULL
    ORDER BY se.posting_date
""", (code,), as_dict=True)

print(f'- Evrak sayısı: {len(uretim)}')
print('| Tarih | Evrak No | Miktar (kg) |')
print('|---|---|---:|')
total = 0.0
for r in uretim:
    print(f"| {r['posting_date']} | {r['evrak_no'] if 'evrak_no' in r else r['name']} | {float(r['qty']):.2f} |")
    total += float(r['qty'] or 0)
print(f"\n- **TOPLAM ÜRETİM: {total:.2f} kg**")

# 3) Stok hareketleri (tüm)
print('\n## TÜM STOK HAREKETLERİ')
sle = frappe.db.sql("""
    SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
    FROM `tabStock Ledger Entry`
    WHERE item_code = %s
      AND docstatus = 1
      AND is_cancelled = 0
      AND posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY posting_date, posting_time
""", (code,), as_dict=True)
print(f'- Toplam hareket: {len(sle)}')
giren = 0.0
cikan = 0.0
for r in sle:
    yon = "GİRİŞ" if float(r['actual_qty']) > 0 else "ÇIKIŞ"
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")
    if float(r['actual_qty']) > 0:
        giren += float(r['actual_qty'])
    else:
        cikan += abs(float(r['actual_qty']))
print(f"\n- Toplam giriş: {giren:.2f} kg")
print(f"- Toplam çıkış: {cikan:.2f} kg")
print(f"- Net: {giren - cikan:.2f} kg")
print(f"- Son bakiye: {float(sle[-1]['qty_after_transaction']):.2f} kg" if sle else "")

# 4) Voucher type dağılımı
print('\n## VOUCHER TYPE DAĞILIMI')
type_count = defaultdict(int)
type_qty = defaultdict(float)
for r in sle:
    type_count[r['voucher_type']] += 1
    type_qty[r['voucher_type']] += float(r['actual_qty'] or 0)
print('| Tip | Adet | Toplam |')
print('|---|---:|---:|')
for t in sorted(type_count.keys()):
    print(f"| {t} | {type_count[t]} | {type_qty[t]:.2f} |")

# 5) Çıkışlar - nereye gitmiş?
print('\n## ÇIKIŞLAR (Kullanılan yerler)')
cikislar = [r for r in sle if float(r['actual_qty']) < 0]
cikis_yer = defaultdict(float)
for r in cikislar:
    cikis_yer[r['voucher_no']] += abs(float(r['actual_qty']))
print('| Evrak No | Toplam (kg) |')
print('|---|---:|')
for evrak, qty in sorted(cikis_yer.items(), key=lambda x: -x[1]):
    print(f"| {evrak} | {qty:.2f} |")
