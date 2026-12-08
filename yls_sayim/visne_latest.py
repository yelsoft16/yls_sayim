import frappe

def _supplier_name(s):
    return frappe.db.get_value('Supplier', s, 'supplier_name') or s or ''


def latest_for_item(code):
    item_name = frappe.db.get_value('Item', code, 'item_name') or code
    # Latest submitted Purchase Invoice row
    pi = frappe.db.sql("""
        SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 1
    """, (code,), as_dict=True)
    if pi:
        r = pi[0]
        return {
            'code': code,
            'item_name': item_name,
            'doctype': 'Fatura',
            'evrak_no': r.evrak_no,
            'tarih': str(r.posting_date),
            'tedarikci': _supplier_name(r.supplier),
            'miktar': float(r.qty or 0),
            'birim_fiyat': float(r.rate or 0),
            'tutar': float(r.amount or 0),
        }
    pr = frappe.db.sql("""
        SELECT p.name AS evrak_no, p.posting_date, p.supplier, c.qty, c.rate, c.amount
        FROM `tabPurchase Receipt` p
        INNER JOIN `tabPurchase Receipt Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %s
        ORDER BY p.posting_date DESC, p.creation DESC, c.idx DESC
        LIMIT 1
    """, (code,), as_dict=True)
    if pr:
        r = pr[0]
        return {
            'code': code,
            'item_name': item_name,
            'doctype': 'İrsaliye',
            'evrak_no': r.evrak_no,
            'tarih': str(r.posting_date),
            'tedarikci': _supplier_name(r.supplier),
            'miktar': float(r.qty or 0),
            'birim_fiyat': float(r.rate or 0),
            'tutar': float(r.amount or 0),
        }
    return None


def execute():
    # Önce doğrudan vişne/teneke kutu ile ilgili tüm ürünleri çıkar
    items = frappe.db.sql("""
        SELECT name, item_name
        FROM tabItem
        WHERE LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
           OR LOWER(item_name) LIKE %s
        ORDER BY name
    """, ('%vişne%', '%visne%', '%teneke kutu%', '%furikon vişne%', '%vişne konserves%'), as_dict=True)

    if not items:
        print('Eşleşen ürün bulunamadı.')
        return

    # En anlamlı ana ürünleri öne al
    priority = []
    for code, _ in [(r.name, r.item_name) for r in items]:
        nm = (frappe.db.get_value('Item', code, 'item_name') or '').lower()
        if 'vişne konservesi' in nm or 'vışne konservesi' in nm or 'visne konservesi' in nm:
            priority.append(code)
        elif 'teneke kutu' in nm and 'vişne' in nm:
            priority.append(code)
    # de-dup preserve order
    seen = set()
    ordered = []
    for c in priority:
        if c not in seen:
            ordered.append(c)
            seen.add(c)
    for c, _ in [(r.name, r.item_name) for r in items]:
        if c not in seen:
            ordered.append(c)
            seen.add(c)

    results = []
    for code in ordered:
        row = latest_for_item(code)
        if row:
            results.append(row)

    print('| Ürün Kodu | Ürün Adı | Evrak Türü | Evrak No | Tarih | Tedarikçi | Miktar | Birim Fiyat | Tutar |')
    print('|---|---|---|---|---|---|---:|---:|---:|')
    for r in results:
        print(f"| {r['code']} | {r['item_name']} | {r['doctype']} | {r['evrak_no']} | {r['tarih']} | {r['tedarikci']} | {r['miktar']:.2f} | {r['birim_fiyat']:.2f} | {r['tutar']:.2f} |")

    # Ayrıca kullanıcıya ilk sıradaki en muhtemel ürünü açıkça belirt
    if results:
        top = results[0]
        print()
        print(f"En muhtemel hedef ürün: {top['code']} | {top['item_name']}")
        print(f"Son kayıt: {top['evrak_no']} / {top['tarih']} / {top['birim_fiyat']:.2f}")
