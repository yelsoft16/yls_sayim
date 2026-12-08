import frappe

evrak = 'MAT-STE-2026-00217'

# 1) Bu evraktaki TÜM kalemler
items = frappe.db.sql("""
    SELECT item_code, item_name, qty, uom, t_warehouse, s_warehouse
    FROM `tabStock Entry Detail`
    WHERE parent = %s
    ORDER BY idx
""", (evrak,), as_dict=True)

print(f'## {evrak} - TÜM KALEMLER')
print('| Ürün Kodu | Ürün Adı | Miktar | Birim | Yön |')
print('|---|---|---:|---|---|')
for it in items:
    yon = "ÜRETİLEN" if it['t_warehouse'] else ("KULLANILAN" if it['s_warehouse'] else "DİĞER")
    print(f"| {it['item_code']} | {it['item_name']} | {float(it['qty']):.2f} | {it['uom'] or ''} | {yon} |")

# 2) Şurubun üretildiği evrakları bul (bu evrakta kullanılan 326 kg şurubun nereden geldiğini tespit et)
# Stok hareketine bakalım
sle_rows = frappe.db.sql("""
    SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, qty_after_transaction
    FROM `tabStock Ledger Entry`
    WHERE item_code = 'YMM 0001'
      AND docstatus = 1
      AND is_cancelled = 0
      AND actual_qty < 0
      AND voucher_no = %s
    ORDER BY posting_date, posting_time
""", (evrak,), as_dict=True)

print(f'\n## {evrak} - VİŞNE ŞURUBU STOK HAREKETLERİ (ÇIKIŞ)')
for r in sle_rows:
    print(f"| {r['posting_date']} {r['posting_time']} | {r['voucher_type']} | {r['voucher_no']} | {float(r['actual_qty']):.2f} | {float(r['qty_after_transaction']):.2f} |")

# 3) VİŞNE ŞURUBU üretim kayıtlarını bul - 1 kg şurup için ne kadar şeker+fruktoz kullanılmış
print(f'\n## VİŞNE ŞURUBU ÜRETİM EVRAKLARI (Şeker+fruktoz oranı)')
surup_uretim = frappe.db.sql("""
    SELECT se.name, se.posting_date
    FROM `tabStock Entry` se
    WHERE se.docstatus = 1
      AND se.stock_entry_type = 'Manufacture'
      AND se.name IN (
        SELECT parent FROM `tabStock Entry Detail`
        WHERE t_warehouse IS NOT NULL AND item_code = 'YMM 0001'
      )
    ORDER BY se.posting_date
""", as_dict=True)

print(f'Şurup üretim evrak sayısı: {len(surup_uretim)}')

# Her üretim evrakında 1 kg şurup için ne kadar şeker+fruktoz kullanılmış
toplam_seker = 0.0
toplam_fruktoz = 0.0
toplam_surup = 0.0
sefer_sayisi = 0
for s in surup_uretim:
    items = frappe.db.sql("""
        SELECT item_code, qty, t_warehouse, s_warehouse
        FROM `tabStock Entry Detail`
        WHERE parent = %s
    """, (s['name'],), as_dict=True)
    seker = 0.0
    fruktoz = 0.0
    surup_out = 0.0
    for it in items:
        if it['s_warehouse']:
            if it['item_code'] == 'YHM 0001':  # ŞEKER
                seker += float(it['qty'] or 0)
            elif it['item_code'] == 'YHM 0004':  # FRUKTOZ
                fruktoz += float(it['qty'] or 0)
        if it['t_warehouse'] and it['item_code'] == 'YMM 0001':
            surup_out += float(it['qty'] or 0)
    if surup_out > 0:
        sefer_sayisi += 1
        toplam_seker += seker
        toplam_fruktoz += fruktoz
        toplam_surup += surup_out
        print(f"\n  Evrak: {s['name']} ({s['posting_date']})")
        print(f"    Şeker: {seker:.2f} kg")
        print(f"    Fruktoz: {fruktoz:.2f} kg")
        print(f"    Şurup çıktı: {surup_out:.2f} kg")
        print(f"    1 kg şurup için: Şeker {seker / surup_out:.4f} kg, Fruktoz {fruktoz / surup_out:.4f} kg")

print(f'\n## TOPLAM')
print(f"- Toplam şeker: {toplam_seker:.2f} kg")
print(f"- Toplam fruktoz: {toplam_fruktoz:.2f} kg")
print(f"- Toplam şurup çıktı: {toplam_surup:.2f} kg")
if toplam_surup > 0:
    print(f"- **1 kg şurup için şeker: {toplam_seker / toplam_surup:.4f} kg**")
    print(f"- **1 kg şurup için fruktoz: {toplam_fruktoz / toplam_surup:.4f} kg**")
    print(f"- **1 kg şurup için toplam şeker (şeker+fruktoz): {(toplam_seker + toplam_fruktoz) / toplam_surup:.4f} kg**")

# 4) 326 kg şurup için ne kadar şeker hesabı
if toplam_surup > 0:
    seker_orani = toplam_seker / toplam_surup
    fruktoz_orani = toplam_fruktoz / toplam_surup
    print(f'\n## 326 KG VİŞNE ŞURUBU İÇİN HESAP')
    print(f'- 326 × {seker_orani:.4f} = {326 * seker_orani:.2f} kg ŞEKER')
    print(f'- 326 × {fruktoz_orani:.4f} = {326 * fruktoz_orani:.2f} kg FRUKTOZ')
    print(f'- Toplam şeker: {326 * (seker_orani + fruktoz_orani):.2f} kg')
