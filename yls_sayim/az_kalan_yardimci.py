import frappe


def execute():
    print('=== Az Kalan Yardımcı Malzemeler ===\n')

    # Yardımcı Malzeme depolarında stokta olan itemler
    rows = frappe.db.sql("""
        SELECT
            b.item_code,
            i.item_name,
            b.warehouse,
            b.actual_qty,
            i.stock_uom
        FROM `tabBin` b
        JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.warehouse LIKE '%Yardımcı Malzeme%'
          AND b.actual_qty > 0
        ORDER BY b.actual_qty ASC, i.item_name ASC
    """, as_dict=True)

    if not rows:
        print('Yardımcı Malzeme deposunda stok bulunamadı.')
        return

    # Eşik: 500 altı "az" kabul edilsin (istersen değiştirebiliriz)
    esik = 500
    azlar = [r for r in rows if r.actual_qty < esik]

    if not azlar:
        print(f'{esik} altı yardımcı malzeme yok.')
        return

    print(f'Kriter: {esik} altı stoklar\n')
    print(f"{'Kod':<12} {'Ürün Adı':<45} {'Depo':<28} {'Miktar':>12} {'Birim':>8}")
    print('-' * 110)
    for r in azlar:
        depo = (r.warehouse or '').replace(' - FURISAN', '')
        ad = (r.item_name or '')[:44]
        print(f"{r.item_code:<12} {ad:<45} {depo:<28} {r.actual_qty:>12.2f} {r.stock_uom:>8}")

    print(f'\nToplam kayıt: {len(azlar)}')
