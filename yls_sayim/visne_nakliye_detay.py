import frappe

# Kullanıcının 58.000 TL ödediğini söylediği fatura — kontrol edelim
# 50.000 TL görünen tutarlar için KDV hariç/dahil ayrımı yapalım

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
      AND (
        LOWER(c.item_name) LIKE '%nakliye%' OR LOWER(c.item_name) LIKE '%navlun%'
        OR LOWER(c.item_name) LIKE '%tasima%' OR LOWER(c.item_name) LIKE '%taşıma%'
        OR LOWER(c.item_name) LIKE '%nak%' OR LOWER(c.item_name) LIKE '%lojistik%'
      )
      AND (
        LOWER(c.item_name) LIKE '%visne%' OR LOWER(c.item_name) LIKE '%vişne%'
        OR LOWER(c.item_name) LIKE '%kiraz%' OR LOWER(c.item_name) LIKE '%anadolu%'
        OR LOWER(c.item_name) LIKE '%aep%' OR LOWER(c.item_name) LIKE '%penkon%'
      )
    ORDER BY p.posting_date ASC
""", as_dict=True)

print('# ==========================================')
print('# VİŞNE NAKLİYE FATURALARI (KDV Hariç / KDV Dahil)')
print('# ==========================================\n')

if not rows:
    print('Kayıt bulunamadı')
    raise SystemExit

# Tedarikçi bazlı özet (hem KDV hariç hem KDV dahil)
sup_kdv_haric = {}
sup_kdv_dahil = {}
sup_count = {}
for r in rows:
    sup = r['supplier']
    if not sup:
        sup = 'Bilinmiyor'
    sup_kdv_haric[sup] = sup_kdv_haric.get(sup, 0) + float(r['kdv_haric'] or 0)
    sup_kdv_dahil[sup] = sup_kdv_dahil.get(sup, 0) + float(r['kdv_dahil'] or 0)
    sup_count[sup] = sup_count.get(sup, 0) + 1

print('## Tedarikçiler (KDV Hariç)')
print('| Tedarikçi Kodu | Tedarikçi Adı | Fatura Sayısı | KDV Hariç Toplam | KDV Dahil Toplam |')
print('|---|---|---:|---:|---:|')
for sup in sorted(sup_kdv_haric.keys(), key=lambda x: -sup_kdv_dahil[x]):
    sup_name = frappe.db.get_value('Supplier', sup, 'supplier_name') or sup
    print(f"| {sup} | {sup_name} | {sup_count[sup]} | {sup_kdv_haric[sup]:.2f} | {sup_kdv_dahil[sup]:.2f} |")

print('\n## Detay (Tüm Faturalar)')
print('| Tarih | Evrak No | Tedarikçi | Kalem Net | KDV Hariç | KDV | KDV Dahil | Kalan |')
print('|---|---|---|---:|---:|---:|---:|---:|')

total_kdv_haric = 0.0
total_kdv_dahil = 0.0
for r in rows:
    sup = r['supplier'] or ''
    print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {float(r['kalem_net'] or 0):.2f} | {float(r['kdv_haric'] or 0):.2f} | {float(r['kdv_tutari'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")
    total_kdv_haric += float(r['kdv_haric'] or 0)
    total_kdv_dahil += float(r['kdv_dahil'] or 0)

print(f"| **TOPLAM** | - | - | - | **{total_kdv_haric:.2f}** | - | **{total_kdv_dahil:.2f}** | - |")

# Ödeme yapılan faturaları bul
print('\n## ÖDEME YAPILAN FATURALAR (outstanding=0)')
print('| Tarih | Evrak No | Tedarikçi | KDV Hariç | KDV Dahil |')
print('|---|---|---|---:|---:|')
for r in rows:
    if float(r['kalan'] or 0) == 0:
        sup = r['supplier'] or ''
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {float(r['kdv_haric'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} |")

print('\n## KALAN ÖDEMESİ OLAN FATURALAR (outstanding>0)')
print('| Tarih | Evrak No | Tedarikçi | KDV Hariç | KDV Dahil | Kalan |')
print('|---|---|---|---:|---:|---:|')
for r in rows:
    if float(r['kalan'] or 0) > 0:
        sup = r['supplier'] or ''
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {float(r['kdv_haric'] or 0):.2f} | {float(r['kdv_dahil'] or 0):.2f} | {float(r['kalan'] or 0):.2f} |")

# 58.000 TL ödeme yaptığınız faturayı bul
print('\n## 58.000 TL İLE EŞLEŞEN FATURALAR (kdv_haric 58000 veya grand_total 58000)')
print('| Tarih | Evrak No | Tedarikçi | Kalem Net | KDV Hariç | KDV Dahil |')
print('|---|---|---|---:|---:|---:|')
for r in rows:
    net = float(r['kalem_net'] or 0)
    h = float(r['kdv_haric'] or 0)
    d = float(r['kdv_dahil'] or 0)
    if abs(net - 58000) < 1 or abs(h - 58000) < 1 or abs(d - 58000) < 1:
        sup = r['supplier'] or ''
        print(f"| {r['posting_date']} | {r['evrak_no']} | {sup} | {net:.2f} | {h:.2f} | {d:.2f} |")
