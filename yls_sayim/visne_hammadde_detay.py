import frappe


def execute():
    stock_entries = [
        'MAT-STE-2026-00136',
        'MAT-STE-2026-00137',
        'MAT-STE-2026-00138',
        'MAT-STE-2026-00139',
        'MAT-STE-2026-00140',
        'MAT-STE-2026-00141',
        'MAT-STE-2026-00142',
        'MAT-STE-2026-00143',
    ]

    print('| Evrak No | Tarih | Satır | Ürün Kodu | Ürün Adı | Miktar | İsFinished | S Ambar | T Ambar |')
    print('|---|---|---|---|---|---:|---|---|---|')
    for name in stock_entries:
        doc = frappe.get_doc('Stock Entry', name)
        for r in doc.items:
            print(
                f"| {doc.name} | {doc.posting_date} | {r.idx} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | {int(getattr(r, 'is_finished_item', 0))} | {r.s_warehouse or ''} | {r.t_warehouse or ''} |"
            )

    print('\n## BOM araştırması')
    bom_rows = frappe.db.sql("""
        SELECT name, item, quantity, is_active, is_default, docstatus
        FROM `tabBOM`
        WHERE item IN %(items)s
        ORDER BY item, creation DESC
    """, {"items": ('MMV 0001-1', 'MMV 0007')}, as_dict=True)
    print('| BOM | Item | Miktar | Aktif | Varsayılan | Durum |')
    print('|---|---|---:|---|---|---|')
    for b in bom_rows:
        print(f"| {b.name} | {b.item} | {float(b.quantity or 0):.2f} | {b.is_active} | {b.is_default} | {b.docstatus} |")

    if not bom_rows:
        print('| - | Kayıt bulunamadı | - | - | - | - |')
