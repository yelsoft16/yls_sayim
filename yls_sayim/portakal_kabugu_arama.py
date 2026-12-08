import frappe

def _supplier_name(name):
    return frappe.db.get_value('Supplier', name, 'supplier_name') or name or ''


def execute():
    print('| Belge | Evrak No | Tarih | Ürün Kodu | Ürün Adı | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---|---:|---:|---:|')

    queries = [
        ('Purchase Invoice', 'Purchase Invoice Item', 'Fatura'),
        ('Purchase Receipt', 'Purchase Receipt Item', 'İrsaliye'),
    ]

    found = []
    for doctype, child, label in queries:
        rows = frappe.db.sql(f"""
            SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.item_code, c.item_name, c.description, c.qty, c.rate, c.amount
            FROM `tab{doctype}` p
            INNER JOIN `tab{child}` c ON c.parent = p.name
            WHERE p.docstatus = 1
              AND (
                  LOWER(COALESCE(c.item_name, '')) LIKE %s
                  OR LOWER(COALESCE(c.description, '')) LIKE %s
                  OR LOWER(COALESCE(c.item_code, '')) LIKE %s
              )
            ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
            LIMIT 50
        """, ('%portakal kabuğu%', '%portakal kabuğu%', '%portakal%'), as_dict=True)
        for r in rows:
            found.append((label, r))

    if not found:
        print('| - | Kayıt bulunamadı | - | - | - | - | - | - | - |')
        return

    seen = set()
    for label, r in found:
        key = (label, r.evrak_no, r.item_code, float(r.qty or 0), float(r.rate or 0), float(r.amount or 0))
        if key in seen:
            continue
        seen.add(key)
        supplier = _supplier_name(r.supplier)
        print(f"| {label} | {r.evrak_no} | {r.posting_date} | {r.item_code} | {r.item_name} | {supplier} | {float(r.qty or 0):.2f} | {float(r.rate or 0):.2f} | {float(r.amount or 0):.2f} |")
