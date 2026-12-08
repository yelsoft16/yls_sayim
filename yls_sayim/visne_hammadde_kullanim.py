import frappe


def execute():
    entries = [
        'MAT-STE-2026-00136',
        'MAT-STE-2026-00137',
        'MAT-STE-2026-00138',
        'MAT-STE-2026-00139',
        'MAT-STE-2026-00140',
        'MAT-STE-2026-00141',
        'MAT-STE-2026-00142',
        'MAT-STE-2026-00143',
    ]

    print('| Evrak No | Tarih | Üretilen Ürün | Üretim Miktarı |')
    print('|---|---|---|---:|')

    total_finished = 0.0
    for name in entries:
        doc = frappe.get_doc('Stock Entry', name)
        finished = [r for r in doc.items if getattr(r, 'is_finished_item', 0)]
        if finished:
            for r in finished:
                qty = float(r.qty or 0)
                total_finished += qty
                print(f'| {doc.name} | {doc.posting_date} | {r.item_name} ({r.item_code}) | {qty:.2f} |')

    print(f'| **TOPLAM** | - | - | **{total_finished:.2f}** |')

    print('\n| Evrak No | Tarih | Hammadde | Miktar | Birim |')
    print('|---|---|---|---:|---|')

    total_vişne = 0.0
    found = False
    for name in entries:
        doc = frappe.get_doc('Stock Entry', name)
        for r in doc.items:
            nm = (r.item_name or '').lower()
            code = (r.item_code or '').lower()
            if ('vişne' in nm or 'visne' in nm or 'vişne' in code or 'visne' in code) and not getattr(r, 'is_finished_item', 0):
                qty = float(r.qty or 0)
                total_vişne += qty
                found = True
                print(f'| {doc.name} | {doc.posting_date} | {r.item_name} ({r.item_code}) | {qty:.2f} | {r.uom or ""} |')

    if not found:
        print('| - | - | Vişne hammaddesi satırı bulunamadı | - | - |')

    print()
    print(f'TOPLAM ÜRETİM: {total_finished:.2f}')
    print(f'TOPLAM KULLANILAN VİŞNE HAMMADDESİ: {total_vişne:.2f}')
    if total_finished:
        print(f'Birim başına vişne hammaddesi: {total_vişne / total_finished:.4f}')
