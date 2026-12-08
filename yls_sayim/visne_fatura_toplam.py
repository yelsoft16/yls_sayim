import frappe

raw_code = 'HMV 0002'  # sapsız vişne

# 1) Faturadaki sapsız vişne toplamı
fat_rows = frappe.db.sql("""
    SELECT
        p.name,
        p.posting_date,
        p.bill_no,
        c.qty,
        c.rate,
        c.amount
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND c.item_code = %s
      AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY p.posting_date
""", (raw_code,), as_dict=True)

print('## SAPSIZ VİŞNE FATURALARI (Temmuz 2026)')

# Tekilleştirme (her fatura bir kez)
seen = set()
unique_fat = []
for r in fat_rows:
    if r['name'] in seen:
        continue
    seen.add(r['name'])
    unique_fat.append(r)

print(f'\nFatura sayısı: {len(unique_fat)}')
print(f'Fatura kalem sayısı: {len(fat_rows)}')

# Toplam miktar (fatura kalem toplamı, tekrarlı)
total_qty = sum(float(r['qty'] or 0) for r in fat_rows)
total_amount = sum(float(r['amount'] or 0) for r in fat_rows)
avg_rate = total_amount / total_qty if total_qty else 0

print(f'\n- Fatura kalem toplamı (qty): {total_qty:.2f} kg')
print(f'- Fatura tutar toplamı: {total_amount:.2f} TL')
print(f'- Ortalama birim fiyat: {avg_rate:.4f} TL/kg')

# 2) İrsaliye toplamı ile karşılaştır
irs_rows = frappe.db.sql("""
    SELECT pr.name, pr.posting_date, pri.qty
    FROM `tabPurchase Receipt` pr
    INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
    WHERE pr.docstatus = 1
      AND pri.item_code = %s
      AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    ORDER BY pr.posting_date
""", (raw_code,), as_dict=True)

seen_irs = set()
irs_unique = []
for r in irs_rows:
    if r['name'] in seen_irs:
        continue
    seen_irs.add(r['name'])
    if float(r['qty'] or 0) > 50000:
        continue
    irs_unique.append(r)
irs_total = sum(float(r['qty'] or 0) for r in irs_unique)

print(f'\n## İRSALİYE TOPLAMI')
print(f'- İrsaliye sayısı: {len(irs_unique)}')
print(f'- Toplam: {irs_total:.2f} kg')

print(f'\n## KARŞILAŞTIRMA')
print(f'- Fatura toplam: {total_qty:.2f} kg')
print(f'- İrsaliye toplam: {irs_total:.2f} kg')
print(f'- Fark: {irs_total - total_qty:.2f} kg')
print(f'- Fark yüzdesi: {(irs_total - total_qty) / irs_total * 100 if irs_total else 0:.2f}%')

print(f'\n## FATURA BAZINDA DETAY')
print('| Tarih | Evrak No | Bill No | Miktar (kg) | Birim Fiyat | Tutar |')
print('|---|---|---|---:|---:|---:|')
seen2 = set()
for r in fat_rows:
    if r['name'] in seen2:
        continue
    seen2.add(r['name'])
    # Bu faturadaki toplam kg
    fat_total_qty = sum(float(x['qty'] or 0) for x in fat_rows if x['name'] == r['name'])
    fat_total_amount = sum(float(x['amount'] or 0) for x in fat_rows if x['name'] == r['name'])
    avg = fat_total_amount / fat_total_qty if fat_total_qty else 0
    print(f"| {r['posting_date']} | {r['name']} | {r['bill_no'] or ''} | {fat_total_qty:.2f} | {avg:.4f} | {fat_total_amount:.2f} |")
