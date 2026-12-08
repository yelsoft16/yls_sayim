import frappe


def execute():
    # 1) Farklı sütunlarda: name'de ELMA, description'da NATUR (veya tersi)
    print("## ÇAPRAZ SÜTUN KONTROLÜ (tabItem)")
    r1 = frappe.db.sql("SELECT name, item_name, description FROM `tabItem` WHERE item_name LIKE '%%ELMA%%' AND description LIKE '%%NATUR%%'", as_dict=True)
    r2 = frappe.db.sql("SELECT name, item_name, description FROM `tabItem` WHERE description LIKE '%%ELMA%%' AND item_name LIKE '%%NATUR%%'", as_dict=True)
    print(f"name=ELMA & desc=NATUR: {len(r1)}")
    for r in r1: print(f"| {r['name']} | {r['item_name']} | {r['description']} |")
    print(f"desc=ELMA & name=NATUR: {len(r2)}")
    for r in r2: print(f"| {r['name']} | {r['item_name']} | {r['description']} |")

    # 2) BOM Item: item_name ELMA + description NATUR
    r3 = frappe.db.sql("SELECT parent, item_code, item_name, description FROM `tabBOM Item` WHERE item_name LIKE '%%ELMA%%' AND description LIKE '%%NATUR%%'", as_dict=True)
    print(f"\nBOM Item name=ELMA & desc=NATUR: {len(r3)}")
    for r in r3: print(f"| {r['parent']} | {r['item_code']} | {r['item_name']} | {r['description']} |")

    # 3) 'ÜRÜN AĞACI' geçen sayfa/rapor/workspace
    print("\n## 'ÜRÜN AĞACI' ÖZEL ARAYÜZ")
    for tbl in ("tabPage", "tabReport", "tabWorkspace", "tabDashboard"):
        try:
            rows = frappe.db.sql(f"SELECT name FROM `{tbl}` WHERE name LIKE '%%RÜN%%' OR name LIKE '%%urun%%'", as_dict=True)
            for r in rows:
                print(f"| {tbl}: {r['name']} |")
        except Exception:
            pass

    # 4) Web template / label'da
    print("\n## PRINT FORMAT / LABEL")
    for tbl in ("tabPrint Format", "tabPrint Designer Format", "tabCustom HTML Block"):
        try:
            rows = frappe.db.sql(f"SELECT name FROM `{tbl}` WHERE name LIKE '%%RÜN%%' OR name LIKE '%%ÜRÜN%%' OR name LIKE '%%ELMA%%' LIMIT 10", as_dict=True)
            for r in rows:
                print(f"| {tbl}: {r['name']} |")
        except Exception:
            pass

    # 5) Son 10 günde oluşturulan item (yeni kart olabilir)
    print("\n## SON 15 GÜNDE OLUŞTURULAN ITEM'LAR")
    items = frappe.db.sql(
        "SELECT name, item_name, creation FROM `tabItem` WHERE creation >= DATE_SUB(NOW(), INTERVAL 15 DAY) ORDER BY creation DESC LIMIT 20",
        as_dict=True)
    print(f"({len(items)})")
    for r in items:
        print(f"| {r['name']} | {r['item_name']} | {str(r['creation'])[:16]} |")

    # 6) 'ELMA' içeren TÜM item'ların marka alanı
    print("\n## ELMA ÜRÜNLERİN MARKA ALANI")
    b = frappe.db.sql("SELECT name, item_name, brand FROM `tabItem` WHERE item_name LIKE '%%ELMA%%' AND brand IS NOT NULL AND brand != ''", as_dict=True)
    for r in b:
        print(f"| {r['name']} | {r['item_name']} | marka={r['brand']} |")
    if not b:
        print("(marka alanı dolu elma ürünü yok)")
    return {}