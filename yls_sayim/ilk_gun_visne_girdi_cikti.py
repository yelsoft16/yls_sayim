import frappe


def execute():
    target_date = '2026-07-03'
    finished_codes = ('MMV 0001-1', 'MMV 0007')
    raw_code = 'HMV 0002'

    se = frappe.db.sql("""
        SELECT name, posting_date, stock_entry_type
        FROM `tabStock Entry`
        WHERE docstatus = 1
          AND stock_entry_type = 'Manufacture'
          AND posting_date = %(d)s
        ORDER BY name
    """, {"d": target_date}, as_dict=True)

    print(f'## {target_date} üretim belgeleri ({len(se)} adet)')
    print('| Evrak No | Tipi |')
    print('|---|---|')
    for s in se:
        print(f"| {s.name} | {s.stock_entry_type} |")

    print('\n## Hammadde ve çıktı (girdi/çıktı) detayı')
    for s in se:
        items = frappe.db.sql("""
            SELECT item_code, item_name, qty, uom, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
            ORDER BY idx ASC
        """, (s.name,), as_dict=True)
        print(f'\n### {s.name}')
        print('| Yön | Ürün Kodu | Ürün Adı | Miktar | Birim | S Ambar | T Ambar |')
        print('|---|---|---|---:|---|---|---|')
        for r in items:
            if r.t_warehouse:
                yon = 'ÇIKTI'
            elif r.s_warehouse:
                yon = 'GİRDİ'
            else:
                yon = '-'
            print(f"| {yon} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | {r.uom or ''} | {r.s_warehouse or ''} | {r.t_warehouse or ''} |")

    # 3 Temmuz özel özet
    print('\n## 3 Temmuz özet')
    raw_total = 0.0
    fin_total = 0.0
    for s in se:
        items = frappe.db.sql("""
            SELECT item_code, item_name, qty, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
        """, (s.name,), as_dict=True)
        for r in items:
            if r.item_code == raw_code and not r.t_warehouse:
                raw_total += float(r.qty or 0)
            if r.item_code in finished_codes and r.t_warehouse:
                fin_total += float(r.qty or 0)

    print(f'- Toplam sapsız vişne (HMV 0002) girdi: {raw_total:.2f} kg')
    print(f'- Toplam VİŞNE KONSERVESİ 5/1 (MMV 0001-1 + MMV 0007) çıktı: {fin_total:.2f} adet')
    if fin_total:
        print(f'- Randıman: {raw_total / fin_total:.4f} kg/adet')
