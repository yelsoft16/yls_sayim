import frappe
from collections import defaultdict


def execute():
    start_date = '2026-06-01'
    ship_warehouse = 'Sevkiyat - FURISAN'

    rows = frappe.db.sql("""
        SELECT
            se.posting_date AS tarih,
            se.name AS evrak_no,
            se.stock_entry_type,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.uom,
            sed.t_warehouse,
            sed.is_finished_item
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.posting_date >= %(start_date)s
          AND sed.t_warehouse = %(ship_warehouse)s
        ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
    """, {"start_date": start_date, "ship_warehouse": ship_warehouse}, as_dict=True)

    print('| Tarih | Evrak No | İsim | Belge Türü | Ürün Kodu | Ürün Adı | Miktar | Birim | Hedef Ambar |')
    print('|---|---|---|---|---|---|---:|---|---|')

    if not rows:
        print('| - | - | - | Kayıt bulunamadı | - | - | -: | - | - |')
        return

    by_product = defaultdict(float)
    by_date = defaultdict(float)
    total_qty = 0.0

    for r in rows:
        qty = float(r.qty or 0)
        total_qty += qty
        by_product[(r.item_code, r.item_name)] += qty
        by_date[r.tarih] += qty
        owner = frappe.db.get_value('Stock Entry', r.evrak_no, 'owner') or ''
        isim = owner.split('@')[0] if '@' in owner else (owner or 'FURISAN')
        print(f"| {r.tarih} | {r.evrak_no} | {isim} | {r.stock_entry_type or ''} | {r.item_code} | {r.item_name} | {qty:.2f} | {r.uom or ''} | {r.t_warehouse or ''} |")

    print('\n## Ürün bazlı toplam')
    print('| Ürün Kodu | Ürün Adı | Toplam Miktar |')
    print('|---|---|---:|')
    for (code, name), qty in sorted(by_product.items(), key=lambda x: (-x[1], x[0][0])):
        print(f'| {code} | {name} | {qty:.2f} |')

    print('\n## Gün bazlı toplam')
    print('| Tarih | Toplam Miktar |')
    print('|---|---:|')
    for d, qty in sorted(by_date.items()):
        print(f'| {d} | {qty:.2f} |')

    print(f"\nToplam satır: {len(rows)}")
    print(f"Toplam miktar: {total_qty:.2f}")
