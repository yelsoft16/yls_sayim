import frappe


def execute():
    # 1) BOM-HME 0002-001 tam yapı (elma püre üretim ağacı)
    print("## BOM-HME 0002-001 (ELMA PÜRE) TAM YAPI")
    b = frappe.db.sql(
        """SELECT name, item, item_name, quantity, uom, docstatus, is_default, is_active, rm_cost_as_per FROM `tabBOM` WHERE name='BOM-HME 0002-001'""",
        as_dict=True)[0]
    print(f"| {b['name']} | {b['item']} - {b['item_name']} | çıktı={b['quantity']} {b['uom']} | ds={b['docstatus']} | default={b['is_default']} |")
    items = frappe.db.sql("SELECT item_code, item_name, qty, uom, stock_qty, stock_uom, rate FROM `tabBOM Item` WHERE parent='BOM-HME 0002-001' ORDER BY idx", as_dict=True)
    for i in items:
        print(f"|   {i['item_code']} - {i['item_name']} | {i['qty']} {i['uom']} | stok: {i['stock_qty']} {i['stock_uom']} | rate={i['rate']} |")

    # 2) Tüm satış/alış evraklarında 'naturel' (geniş tarama)
    print("\n## EVRAKLARDA 'NATUREL' (geniş)")
    checks = [
        ("tabSales Invoice Item", "item_name"), ("tabSales Invoice Item", "description"),
        ("tabPurchase Invoice Item", "item_name"), ("tabPurchase Invoice Item", "description"),
        ("tabDelivery Note Item", "item_name"), ("tabPurchase Receipt Item", "item_name"),
        ("tabStock Entry Detail", "item_name"), ("tabSales Order Item", "item_name"),
        ("tabPurchase Order Item", "item_name"), ("tabItem", "item_name"),
    ]
    found = False
    for tbl, col in checks:
        try:
            c = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{col}` LIKE '%%NATUREL%%'", as_dict=True)[0]["c"]
            if c:
                found = True
                print(f"| {tbl}.{col} | {c} |")
        except Exception as e:
            pass
    if not found:
        print("hiçbir evrakta 'NATUREL' geçmiyor")

    # 3) 'ELMA' geçen MAMÜL ürünler (ürün ağacı çıktıları)
    print("\n## 'ELMA' GEÇEN MAMÜLLER (BOM çıktıları)")
    m = frappe.db.sql(
        """
        SELECT DISTINCT b.item, b.item_name, COUNT(*) bom_sayisi
        FROM `tabBOM` b WHERE b.item_name LIKE '%%ELMA%%' AND b.docstatus=1
        GROUP BY b.item, b.item_name ORDER BY b.item
        """, as_dict=True)
    for x in m:
        print(f"| {x['item']} | {x['item_name']} | {x['bom_sayisi']} BOM |")

    # 4) Elma hammaddelerinin kullanıldığı BOM'ları özetle (yukarı/aşağı ağaç)
    print("\n## ELMA HAMMADDELERİ ÖZET")
    for kod, ad in [("HME 0001", "ELMA (PÜRELİK/MARMELATLIK)"), ("HME 0002", "ELMA PÜRE (yarı mamul)"), ("HME 0003", "ELMA GRANNY"), ("HME 0004", "ŞEKERLİ KURUTULMUŞ KÜP ELMA"), ("HME 0005", "KIRMIZI ELMA STARKING"), ("YMM 0007", "ELMA PÜRE(KABUK)")]:
        # kaç BOM'da bileşen
        nb = frappe.db.sql("SELECT COUNT(*) c FROM `tabBOM Item` bi INNER JOIN `tabBOM` b ON b.name=bi.parent WHERE bi.item_code=%s AND b.docstatus=1", kod, as_dict=True)[0]["c"]
        # kendi BOM'u var mı
        kb = frappe.db.sql("SELECT COUNT(*) c FROM `tabBOM` WHERE item=%s AND docstatus=1", kod, as_dict=True)[0]["c"]
        print(f"| {kod} | {ad} | {nb} BOM'da bileşen | kendi BOM: {kb} |")
    return {}