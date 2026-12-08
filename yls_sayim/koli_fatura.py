import frappe


def execute():
    # 1) KOLİ içeren tüm ambalaj item'ları
    print("## 'KOLİ' İÇEREN TÜM ITEM'LAR")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%KOLİ%%' OR item_name LIKE '%%KOLI%%'
        ORDER BY name
        """, as_dict=True)
    print(f"({len(items)})")
    for i in items:
        print(f"| {i['name']} | {i['item_name']} | {i['item_group']} | {i['stock_uom']} | pasif={i['disabled']} |")

    # 2) Bu item'ların 2026 alım faturaları
    if items:
        kodlar = [i["name"] for i in items]
        print("\n\n## 2026 ALIM FATURALARI (onaylı)")
        rows = frappe.db.sql(
            """
            SELECT pi.name AS fatura, pi.posting_date, pi.supplier_name, pi.bill_no, pi.status,
                   pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate, pii.net_amount, pi.currency
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pi.docstatus = 1
              AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-12-31'
              AND pii.item_code IN %(k)s
            ORDER BY pi.posting_date, pi.name, pii.idx
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(rows)})")
        for r in rows:
            print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['net_rate']} = {r['net_amount']} {r['currency']} |")

        # 3) Tüm yılların kontrolü
        print("\n\n## TÜM PI GEÇMİŞİ (docstatus 0/1/2, tüm yıl)")
        rows2 = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_amount
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pii.item_code IN %(k)s
            ORDER BY pi.posting_date DESC LIMIT 80
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(rows2)})")
        for r in rows2:
            print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} | {r['qty']} | {r['net_amount']} |")
    return {}