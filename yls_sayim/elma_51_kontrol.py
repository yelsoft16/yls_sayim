import frappe


def execute():
    # 5/1 TNK elma dolgu adayları
    adaylar = {
        "MMD 0002": "MEYVELİ DOLGU CEVİZLİ ELMA 5/1 TNK (NET 4 KG)",
        "MME 0007": "MEYVELİ DOLGU KÜP ELMA 5/1 KG.TNK.",
        "MME 0011": "MEYVELİ DOLGU ELMALI TART 5/1 TNK",
        "MME 0012": "MEYVELİ DOLGU DİLİM ELMA 5/1 Kg TNK",
        "MME 0014": "ELMA KONSERVESİ (DİLİM) 5/1 Kg TNK",
    }

    # 1) Bu ürünlerin TÜM Stock Entry hareketleri (purpose farketmez)
    print("## 5/1 TNK ELMA ÜRÜNLERİNİN TÜM STOCK ENTRY SATIRLARI")
    for kod, ad in adaylar.items():
        rows = frappe.db.sql(
            """
            SELECT se.name, se.posting_date, se.purpose, se.docstatus, sed.qty, sed.s_warehouse, sed.t_warehouse
            FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
            WHERE sed.item_code = %s
            ORDER BY se.posting_date, se.name
            """, kod, as_dict=True)
        print(f"\n### {kod} - {ad}: {len(rows)} kayıt")
        for r in rows:
            print(f"| {r['posting_date']} | {r['name']} | {r['purpose']} | ds={r['docstatus']} | {r['qty']} | {r['s_warehouse']} → {r['t_warehouse']} |")

    # 2) Work Order'lar
    print("\n\n## WORK ORDER'LAR")
    for kod in adaylar:
        wo = frappe.db.sql(
            "SELECT name, transaction_date, docstatus, qty, produced_qty, status FROM `tabWork Order` WHERE production_item=%s ORDER BY transaction_date",
            kod, as_dict=True)
        print(f"\n### {kod}: {len(wo)}")
        for r in wo:
            print(f"| {r['transaction_date']} | {r['name']} | ds={r['docstatus']} | {r['qty']} | üretilen={r['produced_qty']} | {r['status']} |")

    # 3) Stok hareketleri (SLE)
    print("\n\n## STOK LEDGER (SLE)")
    for kod in adaylar:
        sle = frappe.db.sql(
            """
            SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, warehouse
            FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY posting_date
            """, kod, as_dict=True)
        print(f"\n### {kod}: {len(sle)}")
        for r in sle:
            print(f"| {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']} @ {r['incoming_rate']} | {r['warehouse']} |")

    # 4) Satış/alış faturalarında görünüyor mu
    print("\n\n## FATURALARDA")
    for kod in adaylar:
        si = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        pi = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Invoice Item` WHERE item_code=%s", kod, as_dict=True)[0]["c"]
        print(f"| {kod} | satış satırı: {si} | alış satırı: {pi} |")
    return {}