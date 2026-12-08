import frappe


def execute():
    # "Vişne konserve 5/1" ile ilişkili üretim kalemleri
    rows = frappe.db.sql("""
        SELECT
            se.posting_date AS tarih,
            se.name AS evrak_no,
            se.stock_entry_type,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.basic_rate AS rate,
            sed.basic_amount AS amount
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND (
                LOWER(COALESCE(sed.item_name, '')) LIKE %(q1)s
             OR LOWER(COALESCE(sed.item_name, '')) LIKE %(q2)s
             OR LOWER(COALESCE(sed.item_code, '')) LIKE %(q3)s
          )
        ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC, sed.idx ASC
    """, {
        'q1': '%vişne konservesi 5/1%',
        'q2': '%visne konservesi 5/1%',
        'q3': '%mmv 0001%',
    }, as_dict=True)

    print('| Tarih | Evrak No | Ürün Kodu | Ürün Adı | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---:|---:|---:|')

    if not rows:
        print('| - | Kayıt bulunamadı | - | - | - | - | - |')
        return

    toplam_miktar = 0.0
    toplam_tutar = 0.0
    for r in rows:
        qty = float(r.qty or 0)
        rate = float(r.rate or 0)
        amount = float(r.amount or 0)
        toplam_miktar += qty
        toplam_tutar += amount
        print(f'| {r.tarih} | {r.evrak_no} | {r.item_code} | {r.item_name} | {qty:.2f} | {rate:.2f} | {amount:.2f} |')

    print(f'| **TOPLAM** | **{len(rows)} KALem** | - | - | **{toplam_miktar:.2f}** | - | **{toplam_tutar:.2f}** |')

    print('\nÖzet:')
    print(f'- Üretilen satır sayısı: {len(rows)}')
    print(f'- Toplam miktar: {toplam_miktar:.2f}')
    print(f'- Toplam tutar: {toplam_tutar:.2f}')
