import frappe


def execute():
    rows = frappe.db.sql("""
        SELECT
            p.name AS evrak_no,
            p.posting_date,
            p.supplier,
            p.grand_total,
            p.remarks,
            c.item_code,
            c.item_name,
            c.qty,
            c.rate,
            c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND p.posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND (
                LOWER(COALESCE(c.item_name, '')) LIKE %(q1)s
             OR LOWER(COALESCE(c.item_code, '')) LIKE %(q2)s
             OR LOWER(COALESCE(c.description, '')) LIKE %(q1)s
          )
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
    """, {
        'start_date': '2026-06-01',
        'end_date': '2026-06-30',
        'q1': '%visne%',
        'q2': '%visne%',
    }, as_dict=True)

    # Normalize for tr chars
    def norm(s):
        return (s or '').lower().replace('ı', 'i').replace('i̇', 'i').replace('ş', 's').replace('ö', 'o').replace('ü', 'u').replace('ğ', 'g').replace('ç', 'c')

    rows = [r for r in rows if 'visne' in norm(r.item_name) or 'visne' in norm(r.item_code) or 'visne' in norm(r.description) or 'visne' in norm(r.item_code)]

    # Group by evrak
    grouped = {}
    for r in rows:
        grouped.setdefault(r.evrak_no, {
            'evrak_no': r.evrak_no,
            'posting_date': r.posting_date,
            'supplier': r.supplier,
            'grand_total': r.grand_total,
            'remarks': r.remarks,
            'items': []
        })
        grouped[r.evrak_no]['items'].append(r)

    print('| Tarih | Evrak No | Tedarikçi | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---:|---|---:|---:|')

    if not grouped:
        print('| - | - | - | - | - | - | - | - | - |')
        return

    total_amount = 0.0
    total_qty = 0.0
    for evrak_no in sorted(grouped.keys(), key=lambda x: grouped[x]['posting_date'], reverse=True):
        g = grouped[evrak_no]
        sup = frappe.db.get_value('Supplier', g['supplier'], 'supplier_name') or g['supplier']
        for it in g['items']:
            print(f"| {g['posting_date']} | {g['evrak_no']} | {sup} | {it.item_code} | {it.item_name} | {float(it.qty or 0):.2f} | - | {float(it.rate or 0):.2f} | {float(it.amount or 0):.2f} |")
            total_amount += float(it.amount or 0)
            total_qty += float(it.qty or 0)

    print(f"| **TOPLAM** | - | - | - | - | **{total_qty:.2f}** | - | - | **{total_amount:.2f}** |")

    print(f"\nBulunan fatura sayısı: {len(grouped)}")
    print(f"Bulunan kalem sayısı: {len(rows)}")
