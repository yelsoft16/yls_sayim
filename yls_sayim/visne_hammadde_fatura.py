import frappe


def execute():
    # Hammadde vişne: HMV 0002 (SAPSIZ VİŞNE), HMİ 0001, HMİ 0002, HMİ 0003, YMV 0002 gibi
    hammadde_codes = frappe.db.sql("""
        SELECT name, item_name
        FROM `tabItem`
        WHERE LOWER(item_name) LIKE %(q1)s OR LOWER(item_name) LIKE %(q2)s
           OR LOWER(name) LIKE %(q1)s OR LOWER(name) LIKE %(q2)s
    """, {
        'q1': '%sapsiz visne%',
        'q2': '%sapsız visne%',
    }, as_dict=True)

    # Hammadde olanları seç (bitmiş ürünler değil). item_name'de "konservesi" / "şekerleme" / "püre" / "kek" / "kutu" / "teneke" geçmeyen
    def is_hammadde(name):
        if not name:
            return False
        nm = name.lower()
        for excluded in ['konservesi', 'sekerleme', 'şekerleme', 'püre', 'pure', 'kutu', 'teneke', 'ambalaj', 'koli', 'kova', 'dolgu', 'solüsyon', 'sirup']:
            if excluded in nm:
                return False
        return True

    hammadde_codes = [it for it in hammadde_codes if is_hammadde(it.item_name)]
    codes = [it['name'] for it in hammadde_codes]

    print('| Ürün Kodu | Ürün Adı |')
    print('|---|---|')
    for it in hammadde_codes:
        print(f'| {it["name"]} | {it["item_name"]} |')

    if not codes:
        print('\nHammadde vişne bulunamadı.')
        return

    rows = frappe.db.sql("""
        SELECT
            p.name AS evrak_no,
            p.posting_date,
            p.supplier,
            c.item_code,
            c.item_name,
            c.qty,
            c.rate,
            c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND c.item_code IN %(codes)s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
    """, {"codes": tuple(codes)}, as_dict=True)

    print('\n| Tarih | Evrak No | Tedarikçi | Ürün Kodu | Ürün Adı | Miktar | Birim | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---:|---|---:|---:|')

    if not rows:
        print('| - | Kayıt bulunamadı | - | - | - | - | - | - | - |')
        return

    total_amount = 0.0
    total_qty = 0.0
    for r in rows:
        sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier
        print(f"| {r.posting_date} | {r.evrak_no} | {sup} | {r.item_code} | {r.item_name} | {float(r.qty or 0):.2f} | - | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
        total_amount += float(r.amount or 0)
        total_qty += float(r.qty or 0)

    print(f"| **TOPLAM** | - | - | - | - | **{total_qty:.2f}** | - | - | **{total_amount:.2f}** |")
    print(f"\nBulunan fatura sayısı: {len({r.evrak_no for r in rows})}")
    print(f"Bulunan kalem sayısı: {len(rows)}")
