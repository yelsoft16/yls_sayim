import frappe


def execute():
    adaylar = {
        "MMD 0002": "MEYVELİ DOLGU CEVİZLİ ELMA 5/1 TNK (NET 4 KG)",
        "MME 0007": "MEYVELİ DOLGU KÜP ELMA 5/1 KG.TNK.",
        "MME 0011": "MEYVELİ DOLGU ELMALI TART 5/1 TNK",
        "MME 0012": "MEYVELİ DOLGU DİLİM ELMA 5/1 Kg TNK",
        "MME 0014": "ELMA KONSERVESİ (DİLİM) 5/1 Kg TNK",
    }

    # 1) SLE tüm hareketler
    print("## STOK LEDGER (SLE) — 5/1 TNK ELMA ÜRÜNLERİ")
    for kod, ad in adaylar.items():
        sle = frappe.db.sql(
            """
            SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, warehouse
            FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY posting_date
            """, kod, as_dict=True)
        print(f"\n### {kod} - {ad}: {len(sle)} kayıt")
        for r in sle:
            print(f"| {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']} @ {r['incoming_rate']} | {r['warehouse']} |")

    # 2) Work Order (doğru kolonlar)
    print("\n\n## WORK ORDER'LAR")
    for kod in adaylar:
        wo = frappe.db.sql(
            "SELECT name, planned_start_date, docstatus, qty, produced_qty, status FROM `tabWork Order` WHERE production_item=%s ORDER BY planned_start_date",
            kod, as_dict=True)
        print(f"### {kod}: {len(wo)}")
        for r in wo:
            print(f"| {r['planned_start_date']} | {r['name']} | ds={r['docstatus']} | {r['qty']} | üretilen={r['produced_qty']} | {r['status']} |")

    # 3) Fatura ve fiş kontrolü
    print("\n## FATURA/FİŞ KONTROLÜ")
    for kod in adaylar:
        si = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        pi = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Invoice Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        se = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Entry Detail` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        pr = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Receipt Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        dn = frappe.db.sql("SELECT COUNT(*) c FROM `tabDelivery Note Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        print(f"| {kod} | satış: {si} | alış: {pi} | stok fişi: {se} | irsaliye(giriş): {pr} | sevk irsaliyesi: {dn} |")

    # 4) ELMA geçen ve TNK geçen ürünlerin üretim özeti (tüm zamanlar, tek sorgu)
    print("\n\n## ELMA+TNK ÜRÜNLERİN ÜRETİM ÖZETİ (docstatus=1, Manufacture)")
    rows = frappe.db.sql(
        """
        SELECT sed.item_code, sed.item_name, COUNT(DISTINCT se.name) n, SUM(sed.qty) toplam,
               MIN(se.posting_date) ilk, MAX(se.posting_date) son
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus=1 AND se.purpose='Manufacture'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND (sed.item_name LIKE '%%ELMA%%' OR sed.item_name LIKE '%%DOLGU%%')
          AND (sed.item_name LIKE '%%TNK%%' OR sed.item_name LIKE '%%5/1%%')
        GROUP BY sed.item_code, sed.item_name
        ORDER BY sed.item_code
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} - {r['item_name']} | {r['n']} fiş | {r['toplam']} adet | {r['ilk']} → {r['son']} |")

    # 5) 5/1 TNK olup adı NET içeren vs: geniş özet
    print("\n\n## TÜM 'TNK' MAMULLERİN ÜRETİM (5/1 dahil geniş)")
    rows2 = frappe.db.sql(
        """
        SELECT sed.item_code, sed.item_name, COUNT(DISTINCT se.name) n, SUM(sed.qty) toplam,
               MIN(se.posting_date) ilk, MAX(se.posting_date) son
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        INNER JOIN `tabItem` i ON i.name = sed.item_code
        WHERE se.docstatus=1 AND se.purpose='Manufacture'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND i.item_group = 'MAMÜL'
          AND (i.item_name LIKE '%%TNK%%' OR i.item_name LIKE '%%TENEKE%%')
        GROUP BY sed.item_code, sed.item_name
        ORDER BY sed.item_code
        """, as_dict=True)
    print(f"({len(rows2)})")
    for r in rows2:
        print(f"| {r['item_code']} - {r['item_name']} | {r['n']} fiş | {r['toplam']} | {r['ilk']} → {r['son']} |")
    return {}