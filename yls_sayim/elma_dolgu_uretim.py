import frappe


def execute():
    # 1) Aday ürünler: adında ELMA + 5/1 + TNK geçen mamuller
    print("## 'ELMA' + TENKE/5/1 İÇEREN MAMUL KARTLAR")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%ELMA%%'
          AND (item_name LIKE '%%5/1%%' OR item_name LIKE '%%TNK%%' OR item_name LIKE '%%TENEKE%%')
        ORDER BY name
        """, as_dict=True)
    for i in items:
        print(f"| {i['name']} | {i['item_name']} | {i['item_group']} | {i['stock_uom']} | pasif={i['disabled']} |")

    # 2) Daha geniş: ELMA geçen tüm mamuller
    print("\n## TÜM ELMA MAMULLERİ")
    items2 = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%ELMA%%' AND item_group='MAMÜL'
        ORDER BY name
        """, as_dict=True)
    for i in items2:
        print(f"| {i['name']} | {i['item_name']} | {i['stock_uom']} | pasif={i['disabled']} |")

    # 3) Üretim kayıtları: Manufacture Stock Entry, hedef depo girişi
    print("\n\n## ÜRETİM KAYITLARI (Stock Entry purpose=Manufacture, docstatus=1)")
    kodlar = [i["name"] for i in items] + [i["name"] for i in items2]
    kodlar = list(set(kodlar))
    if kodlar:
        se = frappe.db.sql(
            """
            SELECT se.name, se.posting_date, se.posting_time, sed.item_code, sed.item_name,
                   sed.qty, sed.uom, sed.t_warehouse, sed.transfer_qty
            FROM `tabStock Entry` se
            INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
            WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
              AND sed.item_code IN %(k)s
              AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            ORDER BY se.posting_date, se.posting_time, se.name
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(se)})")
        from collections import defaultdict
        toplam = defaultdict(float)
        for r in se:
            print(f"| {r['posting_date']} {str(r['posting_time'])[:5]} | {r['name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} | → {r['t_warehouse']} |")
            toplam[(r["item_code"], r["item_name"])] += float(r["qty"] or 0)
        print("\n## TOPLAM ÜRETİM (ürün bazlı)")
        for (kod, ad), t in sorted(toplam.items()):
            print(f"| {kod} - {ad} | {t:,.0f} |")

        # 4) SLE çapraz kontrol
        print("\n## SLE ÇAPRAZ KONTROL (Stock Ledger Entry, hedef depo +)")
        sle = frappe.db.sql(
            """
            SELECT item_code, COUNT(*) n, SUM(actual_qty) toplam, MIN(posting_date) ilk, MAX(posting_date) son
            FROM `tabStock Ledger Entry`
            WHERE item_code IN %(k)s AND actual_qty > 0
              AND voucher_type = 'Stock Entry'
            GROUP BY item_code ORDER BY item_code
            """, {"k": kodlar}, as_dict=True)
        for r in sle:
            print(f"| {r['item_code']} | {r['n']} kayıt | +{r['toplam']} | {r['ilk']} → {r['son']} |")
    return {}