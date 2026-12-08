import frappe


def execute():
    # 1) 5 aday ürünün kart detayları (oluşturma tarihi, BOM)
    print("## 5/1 TNK ELMA ÜRÜN KARTLARI")
    for kod in ("MMD 0002", "MME 0007", "MME 0011", "MME 0012", "MME 0014"):
        it = frappe.db.sql("SELECT name, item_name, disabled, creation, default_bom FROM `tabItem` WHERE name=%s", kod, as_dict=True)
        for r in it:
            print(f"| {r['name']} | {r['item_name']} | pasif={r['disabled']} | kart_tarihi={str(r['creation'])[:10]} | BOM={r['default_bom'] or '-'} |")

    # 2) Bu 5 kod için HERHANGİ bir Stock Entry var mı (her purpose, her docstatus)
    print("\n## HERHANGİ STOCK ENTRY VAR MI?")
    for kod in ("MMD 0002", "MME 0007", "MME 0011", "MME 0012", "MME 0014"):
        rows = frappe.db.sql(
            """
            SELECT se.name, se.purpose, se.docstatus, se.posting_date, sed.qty
            FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
            WHERE sed.item_code=%s
            """, kod, as_dict=True)
        print(f"| {kod} | {len(rows)} kayıt |")
        for r in rows:
            print(f"|   → {r['posting_date']} {r['name']} {r['purpose']} ds={r['docstatus']} qty={r['qty']} |")

    # 3) MME 0007 (KÜP ELMA 5/1 TNK) — sevkiyat detayı
    print("\n## MME 0007 - SEVKİYATLAR (Delivery Note)")
    dn = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer_name, dn.is_return, dni.qty, dn.docstatus, dn.status
        FROM `tabDelivery Note` dn
        INNER JOIN `tabDelivery Note Item` dni ON dni.parent=dn.name
        WHERE dni.item_code='MME 0007'
        ORDER BY dn.posting_date, dn.name
        """, as_dict=True)
    print(f"({len(dn)})")
    for r in dn:
        ret = "İADE" if r["is_return"] else ""
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['customer_name']} | {r['qty']} ADET {ret} |")

    # 4) MME 0007 satış faturaları
    print("\n## MME 0007 - SATIŞ FATURALARI")
    si = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, si.is_return, sii.qty, sii.net_rate, sii.net_amount, si.docstatus
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE sii.item_code='MME 0007'
        ORDER BY si.posting_date, si.name
        """, as_dict=True)
    print(f"({len(si)})")
    for r in si:
        ret = "İADE" if r["is_return"] else ""
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['customer_name'][:35]} | {r['qty']} @ {r['net_rate']} = {r['net_amount']} {ret} |")

    # 5) MME 0007 net bakiye
    print("\n## MME 0007 NET BAKİYE")
    b = frappe.db.sql(
        "SELECT SUM(actual_qty) bakiye FROM `tabStock Ledger Entry` WHERE item_code='MME 0007'", as_dict=True)[0]
    print(f"| Güncel bakiye: {b['bakiye']} ADET |")

    # 6) MME 0007 girişler
    print("\n## MME 0007 GİRİŞLER (+ pozitif)")
    g = frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty
        FROM `tabStock Ledger Entry` WHERE item_code='MME 0007' AND actual_qty > 0 ORDER BY posting_date
        """, as_dict=True)
    for r in g:
        print(f"| {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | +{r['actual_qty']} |")

    # 7) ELMA+5/1+TNK ürünlerinin BOM'ları üretim yapılmış mı — BOM bazlı Work Order kontrolü
    print("\n## WORK ORDER KONTROLÜ (tüm ELMA TNK kodları)")
    for kod in ("MMD 0002", "MME 0007", "MME 0011", "MME 0012", "MME 0014"):
        v = frappe.db.sql("SELECT COUNT(*) c FROM `tabWork Order` WHERE production_item=%s", kod, as_dict=True)[0]["c"]
        print(f"| {kod} | WO: {v} |")
    return {}