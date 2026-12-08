import frappe


def _supplier_name(name):
    return frappe.db.get_value('Supplier', name, 'supplier_name') or name or ''


def _latest_purchase_row(item_code):
    for doctype, child, label in [
        ('Purchase Invoice', 'Purchase Invoice Item', 'Fatura'),
        ('Purchase Receipt', 'Purchase Receipt Item', 'İrsaliye'),
    ]:
        rows = frappe.db.sql(f"""
            SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.qty, c.rate, c.amount
            FROM `tab{doctype}` p
            INNER JOIN `tab{child}` c ON c.parent = p.name
            WHERE p.docstatus = 1 AND c.item_code = %s
            ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
            LIMIT 1
        """, (item_code,), as_dict=True)
        if rows:
            r = rows[0]
            return label, r
    return None, None


def execute():
    code = 'HM 0002'
    item_name = frappe.db.get_value('Item', code, 'item_name') or code
    label, row = _latest_purchase_row(code)

    print('| Ürün Kodu | Ürün Adı | Evrak Türü | Evrak No | Tarih | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---|---:|---:|---:|')
    if not row:
        print(f'| {code} | {item_name} | Kayıt yok | - | - | - | - | - | - |')
        return

    supplier = _supplier_name(row.supplier)
    print(f"| {code} | {item_name} | {label} | {row.evrak_no} | {row.posting_date} | {supplier} | {float(row.qty or 0):.2f} | {float(row.rate or 0):.2f} | {float(row.amount or 0):.2f} |")
