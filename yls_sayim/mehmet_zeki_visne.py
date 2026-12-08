import frappe
from collections import defaultdict

# 1) HMV 0001 (VİŞNE) - sadece MEHMET ZEKİ KILIÇ'tan gelen
print('## HMV 0001 (VİŞNE) - SADECE MEHMET ZEKİ KILIÇ')

# Tedarikçi ID'sini bul
supplier = frappe.db.sql("""
    SELECT name, supplier_name
    FROM `tabSupplier`
    WHERE LOWER(supplier_name) LIKE '%mehmet zeki%'
       OR LOWER(name) LIKE '%mehmet zeki%'
       OR LOWER(supplier_name) LIKE '%kılıç%'
""", as_dict=True)

print(f'\nTedarikçi bulundu:')
for s in supplier:
    print(f'  {s["name"]} - {s["supplier_name"]}')

if not supplier:
    print('Tedarikçi bulunamadı')
    raise SystemExit

# İrsaliyeler
sup_codes = tuple(s['name'] for s in supplier)
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pr.supplier, pr.supplier_name, pri.qty, pri.rate
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = 'HMV 0001'
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND pr.supplier IN %(codes)s
    ORDER BY pr.posting_date
""", {"codes": sup_codes}, as_dict=True)

print(f'\n## İRSALİYELER')
print(f'- İrsaliye sayısı: {len(irs_rows)}')
total_irs = sum(float(r['qty'] or 0) for r in irs_rows)
print(f'- Toplam: {total_irs:.2f} kg')
print('\n| Tarih | Evrak No | Tedarikçi | Miktar |')
print('|---|---|---|---:|')
for r in irs_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {float(r['qty']):.2f} |")

# Faturalar
fat_rows = frappe.db.sql("""
    SELECT p.name, p.posting_date, p.supplier, p.supplier_name, p.bill_no, c.qty, c.rate, c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = 'HMV 0001'
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
      AND p.supplier IN %(codes)s
    ORDER BY p.posting_date
""", {"codes": sup_codes}, as_dict=True)

print(f'\n## FATURALAR')
print(f'- Fatura sayısı: {len(fat_rows)}')
total_fat_qty = sum(float(r['qty'] or 0) for r in fat_rows)
total_fat_amount = sum(float(r['amount'] or 0) for r in fat_rows)
print(f'- Toplam: {total_fat_qty:.2f} kg')
print(f'- Toplam tutar: {total_fat_amount:.2f} TL')
print('\n| Tarih | Evrak No | Bill No | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
print('|---|---|---|---|---:|---:|---:|')
for r in fat_rows:
    print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {r['supplier_name']} | {float(r['qty']):.2f} | {float(r['rate']):.2f} | {float(r['amount']):.2f} |")

# Stok hareketleri (sadece MEHMET ZEKİ KILIÇ'tan gelen)
print(f'\n## STOK HAREKETLERİ (HMV 0001)')
sle_rows = frappe.db.sql("""
    SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
    FROM `tabStock Ledger Entry`
    WHERE item_code = 'HMV 0001'
      AND docstatus = 1
      AND is_cancelled = 0
      AND posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY posting_date, posting_time
""", as_dict=True)
print(f'- Toplam hareket: {len(sle_rows)}')
for r in sle_rows:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} | {r['warehouse']} |")

# Şimdi sadece MEHMET ZEKİ KILIÇ'ın hangi üretim evraklarına girdiğini bul
# Purchase Receipt'ten (HMV 0001) Stock Entry'lere bakalım
print(f'\n## HANGİ ÜRETİM EVRAKLARINA GİRDİ?')
# Önce Purchase Receipt'lerin referansı olan Stock Entry'leri bulalım
# (veya direkt ilgili üretim belgelerini sorgulayalım)
mevzuat_evraklar = set()
# MAT-STE-2026-00176, 00194, 00255 - bunlarda HMV 0001 kullanılmış
uretim_evrak = ['MAT-STE-2026-00176', 'MAT-STE-2026-00194', 'MAT-STE-2026-00255']
for evrak in uretim_evrak:
    items = frappe.db.sql("""
        SELECT item_code, item_name, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
        ORDER BY idx
    """, (evrak,), as_dict=True)
    print(f'\n### {evrak}:')
    for it in items:
        yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
        print(f"  [{yon}] {it['item_code']} ({it['item_name']}): {float(it['qty']):.2f}")
