import frappe


def execute():
    supplier_code = 'MK 0011'
    supplier_name = frappe.db.get_value('Supplier', supplier_code, 'supplier_name') or supplier_code

    print(f'| Tedarikçi Kodu | Tedarikçi Adı |')
    print(f'|---|---|')
    print(f'| {supplier_code} | {supplier_name} |')
    print()

    # İncir ile ilgili item master kayıtları
    items = frappe.db.sql("""
        SELECT name, item_name
        FROM tabItem
        WHERE LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
        ORDER BY name
    """, ('%incir%', '%fig%', '%kuru incir%', '%incirli%'), as_dict=True)

    print('| İtem Kodu | İtem Adı |')
    print('|---|---|')
    for it in items:
        print(f'| {it.name} | {it.item_name} |')
    print()

    # Tedarikçiye ait tüm satın alma kayıtları içinde incir geçenleri ara
    rows = []
    for doctype, child, label in [
        ('Purchase Invoice', 'Purchase Invoice Item', 'Fatura'),
        ('Purchase Receipt', 'Purchase Receipt Item', 'İrsaliye'),
    ]:
        q = f"""
            SELECT
                '{label}' AS belge_turu,
                p.name AS evrak_no,
                p.posting_date,
                p.supplier,
                c.item_code,
                c.item_name,
                c.description,
                c.qty,
                c.rate,
                c.amount,
                c.idx
            FROM `tab{doctype}` p
            INNER JOIN `tab{child}` c ON c.parent = p.name
            WHERE p.docstatus = 1
              AND (
                    p.supplier = %(supplier)s
                    OR LOWER(COALESCE(p.supplier_name, '')) LIKE %(sname)s
                  )
              AND (
                    LOWER(COALESCE(c.item_name, '')) LIKE %(incir)s
                    OR LOWER(COALESCE(c.description, '')) LIKE %(incir)s
                    OR LOWER(COALESCE(c.item_code, '')) LIKE %(incir)s
                  )
            ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        """
        rows.extend(frappe.db.sql(q, {
            'supplier': supplier_code,
            'sname': f'%{supplier_name.lower()}%',
            'incir': '%incir%',
        }, as_dict=True))

    # dedupe and sort latest first
    rows = sorted(rows, key=lambda r: (r.posting_date, r.evrak_no, r.idx), reverse=True)
    seen = set()
    final = []
    for r in rows:
        key = (r.belge_turu, r.evrak_no, r.item_code, float(r.qty or 0), float(r.rate or 0), float(r.amount or 0))
        if key not in seen:
            seen.add(key)
            final.append(r)

    print('| Belge Türü | Evrak No | Tarih | Ürün Kodu | Ürün Adı | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---|---:|---:|---:|')
    if not final:
        print('| - | Kayıt bulunamadı | - | - | - | - | - | - | - |')
    else:
        for r in final:
            sup = frappe.db.get_value('Supplier', r.supplier, 'supplier_name') or r.supplier or ''
            print(f"| {r.belge_turu} | {r.evrak_no} | {r.posting_date} | {r.item_code} | {r.item_name} | {sup} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")

    if final:
        top = final[0]
        sup = frappe.db.get_value('Supplier', top.supplier, 'supplier_name') or top.supplier or ''
        print()
        print('EN SON KAYIT')
        print(f'| Ürün | Evrak No | Tarih | Tedarikçi | Birim Fiyat |')
        print('|---|---|---|---|---:|')
        print(f'| {top.item_name} | {top.evrak_no} | {top.posting_date} | {sup} | {float(top.rate or 0):.2f} |')
