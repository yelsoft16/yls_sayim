import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) ZEKİ FERAH faturaları
    print("## ZEKİ FERAH (SZ 0004) FATURALARI")
    z = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.bill_no, pi.base_grand_total, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate
        FROM `tabPurchase Invoice` pi INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
        WHERE pi.supplier='SZ 0004' ORDER BY pi.posting_date
        """, as_dict=True)
    print(f"({len(z)})")
    for r in z:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} | {num(r['base_grand_total']):,.2f} |")

    # 2) KESTANE geçen TÜM fatura satırları (her tedarikçi, tüm zamanlar)
    print("\n## 'KESTANE' İÇEREN TÜM PI SATIRLARI")
    k = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate, pii.net_amount
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_name LIKE '%%KESTANE%%' OR pii.item_code LIKE '%%KESTANE%%' OR pii.description LIKE '%%KESTANE%%'
        ORDER BY pi.posting_date
        """, as_dict=True)
    print(f"({len(k)})")
    for r in k:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} | {num(r['net_amount']):,.2f} |")

    # 3) 'FERAH' geçen tüm faturalar
    print("\n## 'FERAH' TEDARİKÇİLİ TÜM FATURALAR")
    f = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pi.base_grand_total
        FROM `tabPurchase Invoice` pi WHERE pi.supplier_name LIKE '%%FERAH%%' ORDER BY pi.posting_date
        """, as_dict=True)
    print(f"({len(f)})")
    for r in f:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {num(r['base_grand_total']):,.2f} |")

    # 4) Kestane şekeri ürün kodlarına tüm zamanlar fatura kontrolü
    print("\n## KESTANE ŞEKERİ ÜRÜN KODLARI - PI KONTROLÜ")
    for kod in ("MMK 0009", "MMK 0010", "MMK 0038", "MMK 0015", "MMK 0019", "MMK 0020"):
        n = frappe.db.sql(
            """SELECT COUNT(*) c, MIN(pi.posting_date) ilk FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent WHERE pii.item_code=%s""", kod, as_dict=True)[0]
        print(f"| {kod} | tüm PI: {n['c']} | ilk: {n['ilk']} |")
    return {}