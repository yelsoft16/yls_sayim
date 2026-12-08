import frappe

# Çiğdem Uz'un tüm faturaları
rows = frappe.db.sql("""
    SELECT
        p.name AS evrak_no,
        p.posting_date,
        p.supplier,
        p.bill_no,
        p.bill_date,
        p.net_total AS kdv_haric,
        p.grand_total AS kdv_dahil,
        p.outstanding_amount AS kalan,
        c.item_name,
        c.qty,
        c.rate,
        c.amount AS kalem_tutari,
        c.net_amount AS kalem_net,
        p.total_taxes_and_charges AS kdv_tutari
    FROM `tabPurchase Invoice` p
    INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
    WHERE p.docstatus = 1
      AND p.supplier = 'SUP-2026-00031'
    ORDER BY p.posting_date ASC
""", as_dict=True)

print('# ==========================================')
print('# ÇİĞDEM UZDAN GELEN TÜM FATURALAR')
print('# ==========================================\n')

if not rows:
    print('Kayıt bulunamadı')
    raise SystemExit

# KDV tevkifatı ayrıntıları için Purchase Taxes and Charges tablosuna bakalım
for r in rows:
    print(f'\n## {r["evrak_no"]} - {r["posting_date"]}')
    print(f'- Bill No: {r["bill_no"]}')
    print(f'- Tedarikçi: {r["supplier"]}')
    print(f'- Mal/Hizmet: {r["item_name"]}')
    print(f'- Miktar: {r["qty"]}')
    print(f'- Birim Fiyat: {r["rate"]}')
    print(f'- Kalem Net: {r["kalem_net"]}')
    print(f'- Kalem Tutarı: {r["kalem_tutari"]}')
    print(f'- KDV Hariç (net_total): {r["kdv_haric"]}')
    print(f'- KDV Tutarı: {r["kdv_tutari"]}')
    print(f'- KDV Dahil (grand_total): {r["kdv_dahil"]}')
    print(f'- Kalan (outstanding): {r["kalan"]}')

    # KDV detayları
    kdv_rows = frappe.db.sql("""
        SELECT account_head, description, rate, tax_amount
        FROM `tabPurchase Taxes and Charges`
        WHERE parent = %s
    """, (r['evrak_no'],), as_dict=True)
    if kdv_rows:
        print('  KDV Detayları:')
        for k in kdv_rows:
            print(f"    - {k['account_head']} | {k['description']} | %{k['rate']} | {k['tax_amount']:.2f}")

print('\n## Özet')
total_kdv_haric = sum(float(r['kdv_haric'] or 0) for r in rows)
total_kdv_dahil = sum(float(r['kdv_dahil'] or 0) for r in rows)
total_kalan = sum(float(r['kalan'] or 0) for r in rows)
print(f'- Çiğdem Uz toplam fatura: {len(rows)}')
print(f'- KDV Hariç toplam: {total_kdv_haric:.2f}')
print(f'- KDV Dahil toplam: {total_kdv_dahil:.2f}')
print(f'- Kalan toplam: {total_kalan:.2f}')

print('\n## SORGU: Çiğdem Uz faturası tevkifatlı mı?')
# Çiğdem Uz faturasının kalem net 35000, KDV %20 = 7000, toplam 42000
# Tevkifat varsa 35000*0.20=7000, ödenecek 42000-7000=35000
# Tevkifat yoksa ödenecek 42000
ci_odemez = total_kdv_dahil - 7000 if total_kdv_haric == 35000 else total_kdv_dahil
print(f'- Eğer tevkifat %20 uygulanırsa: 7000 TL düşer, ödenecek {ci_odemez:.2f} TL')
print(f'- Tevkifat yoksa: {total_kdv_dahil:.2f} TL')
