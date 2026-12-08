import frappe


def execute():
    # 1) Kutu/ambalaj benzeri TÜM item'lar (KOLİ dışında KUTU/KARTON/KASA/OLUKLU da)
    print("## GENİŞ AMBALAJ TARAMASI (AMBALAJ grubu)")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%%KOLİ%%' OR item_name LIKE '%%KOLI%%' OR item_name LIKE '%%KUTU%%'
               OR item_name LIKE '%%KARTON%%' OR item_name LIKE '%%KASA%%' OR item_name LIKE '%%OLUKLU%%'
               OR item_name LIKE '%%KOLI %%')
          AND item_group = 'AMBALAJ'
        ORDER BY name
        """, as_dict=True)
    print(f"({len(items)})")
    for i in items:
        print(f"| {i['name']} | {i['item_name']} | {i['stock_uom']} | pasif={i['disabled']} |")

    # 2) Sadece gerçek KOLİ (kutu) kalemlerinin ALIM FATURALARI (tüm zamanlar)
    print("\n\n## GERÇEK KOLİ KUTULARIN ALIM FATURALARI (tüm zamanlar, ds=1)")
    # karton koli kalemlerini seç (etiket/band hariç)
    koli_kodlar = frappe.db.sql(
        """
        SELECT name FROM `tabItem`
        WHERE item_group='AMBALAJ'
          AND (item_name LIKE '%%KOLİ%%' OR item_name LIKE '%%KOLI%%' OR item_name LIKE '%%KUTU%%' OR item_name LIKE '%%KARTON%%' OR item_name LIKE '%%KASA%%')
          AND item_name NOT LIKE '%%ETİKET%%' AND item_name NOT LIKE '%%BAND%%' AND item_name NOT LIKE '%%TENEKE%%'
        """, as_dict=True)
    kodlar = [r["name"] for r in koli_kodlar]
    print(f"kalem sayısı: {len(kodlar)} -> {kodlar}")
    if kodlar:
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name,
                   pii.qty, pii.uom, pii.net_rate, pii.net_amount, pi.currency, pi.bill_no
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pii.item_code IN %(k)s AND pi.docstatus=1
            ORDER BY pi.posting_date, pi.name
            """, {"k": kodlar}, as_dict=True)
        print(f"\nOnaylı fatura satırı: {len(rows)}")
        for r in rows:
            print(f"| {r['posting_date']} | {r['name']} | bill={r['bill_no']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['net_rate']} = {r['net_amount']} {r['currency']} |")

        # 3) İrsaliyeler (faturasız çıkma ihtimali)
        print("\n\n## AYNI KALEMLERİN İRSALİYELERİ (Purchase Receipt)")
        pr = frappe.db.sql(
            """
            SELECT pr.posting_date, pr.name, pr.docstatus, pr.supplier_name, pri.item_code, pri.item_name, pri.qty, pri.uom, pri.rate
            FROM `tabPurchase Receipt` pr
            INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
            WHERE pri.item_code IN %(k)s AND pr.docstatus=1
            ORDER BY pr.posting_date, pr.name
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(pr)})")
        for r in pr:
            print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['rate']} |")

        # 4) Stok hareketleri (sayım girişleri, faturasız)
        print("\n\n## STOK HAREKET ÖZETİ (kalem bazlı girişler)")
        sle = frappe.db.sql(
            """
            SELECT item_code, item_name, voucher_type, COUNT(*) n, SUM(actual_qty) toplam
            FROM `tabStock Ledger Entry`
            WHERE item_code IN %(k)s AND actual_qty > 0
            GROUP BY item_code, item_name, voucher_type
            ORDER BY item_code
            """, {"k": kodlar}, as_dict=True)
        for r in sle:
            print(f"| {r['item_code']} - {r['item_name']} | {r['voucher_type']} | {r['n']} kayıt | +{r['toplam']} |")
    return {}