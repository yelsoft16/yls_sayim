import frappe


def execute():
    # Vişne 5/1 üretimlerinde kullanılan sapsız vişne miktarı ve çıkan ürün miktarı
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

    rows = []
    toplam_hammadde = 0.0
    toplam_cikan = 0.0

    for name in stock_entries:
        doc = frappe.get_doc('Stock Entry', name)
        finished_qty = 0.0
        raw_vişne = 0.0

        for r in doc.items:
            if getattr(r, 'is_finished_item', 0):
                nm = (r.item_name or '').lower()
                if 'vişne konservesi' in nm or 'visne konservesi' in nm:
                    finished_qty += float(r.qty or 0)
            else:
                nm = (r.item_name or '').lower()
                code = (r.item_code or '').lower()
                if 'sapsiz vişne' in nm or 'sapsız vişne' in nm or 'hmv 0002' in code or ('vişne' in nm and 'sapsız' in nm):
                    raw_vişne += float(r.qty or 0)

        if finished_qty > 0:
            rows.append({
                'evrak_no': doc.name,
                'tarih': str(doc.posting_date),
                'hammadde': raw_vişne,
                'cikan': finished_qty,
                'randiman': (raw_vişne / finished_qty) if finished_qty else 0.0,
            })
            toplam_hammadde += raw_vişne
            toplam_cikan += finished_qty

    print('| Tarih | Evrak No | Hammadde (kg) | Çıkan 5/1 (adet) | Randıman (kg/adet) |')
    print('|---|---|---:|---:|---:|')
    for r in rows:
        print(f"| {r['tarih']} | {r['evrak_no']} | {r['hammadde']:.2f} | {r['cikan']:.2f} | {r['randiman']:.4f} |")

    print(f"| **TOPLAM** | - | **{toplam_hammadde:.2f}** | **{toplam_cikan:.2f}** | **{(toplam_hammadde / toplam_cikan) if toplam_cikan else 0.0:.4f}** |")

    print()
    print('## Vişne randımanı')
    print(f'- Toplam hammadde: {toplam_hammadde:.2f} kg')
    print(f'- Toplam çıkan ürün: {toplam_cikan:.2f} adet')
    print(f'- **Randıman: {toplam_hammadde / toplam_cikan:.4f} kg/adet**')

    print()
    print('Not: Bu tanıma göre randıman, 1 kutu vişne konservesi için gereken vişne hammaddesi miktarıdır.')
