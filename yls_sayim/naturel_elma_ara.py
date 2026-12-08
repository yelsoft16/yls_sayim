import frappe


def execute():
    # 1) "NATUREL/NATÜREL ELMA" item kartları
    print("## 'ATUREL ELMA' ITEM KARTLARI")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled, description
        FROM `tabItem`
        WHERE item_name LIKE '%%NATUREL%%ELMA%%' OR item_name LIKE '%%NATÜREL%%ELMA%%'
           OR item_name LIKE '%%NATURAL%%ELMA%%' OR item_name LIKE '%%NATÜR EL%%MA%%'
        ORDER BY name
        """, as_dict=True)
    for i in items:
        print(f"| {i['name']} | {i['item_name']} | {i['item_group']} | {i['stock_uom']} | pasif={i['disabled']} |")
    if not items:
        print("(doğrudan eşleşme yok)")

    # 2) ELMA geçen tüm hammadde/yarı mamul kartları (geniş)
    print("\n## 'ELMA' GEÇEN HM/YRD/YM KARTLARI (geniş tarama)")
    items2 = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%ELMA%%'
          AND item_group NOT IN ('MAMÜL')
        ORDER BY item_group, name
        """, as_dict=True)
    for i in items2:
        print(f"| {i['name']} | {i['item_name']} | {i['item_group']} | {i['stock_uom']} | pasif={i['disabled']} |")

    # 3) BOM Item tablosunda 'elma' geçen bileşenler — hangi BOM'larda?
    print("\n## BOM'LARDA 'ELMA' GEÇEN BİLEŞENLER")
    bi = frappe.db.sql(
        """
        SELECT bi.parent AS bom, b.item AS bom_cikti, b.docstatus, bi.item_code, bi.item_name, bi.qty, bi.uom
        FROM `tabBOM Item` bi
        INNER JOIN `tabBOM` b ON b.name = bi.parent
        WHERE bi.item_name LIKE '%%ELMA%%' OR bi.item_code LIKE '%%ELMA%%'
        ORDER BY bi.item_name, bi.parent
        """, as_dict=True)
    print(f"toplam: {len(bi)}")
    for r in bi:
        print(f"| {r['bom']} | çıktı={r['bom_cikti']} (ds={r['docstatus']}) | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} |")
    return {}