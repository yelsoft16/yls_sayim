import frappe


def execute():
    # 1) %NATUR% geniş pattern
    print("## '%NATUR%' PATTERN (tüm item)")
    for kw in ("%NATUR%", "%NATÜR%", "%NATURELLE%", "%NATURALLY%"):
        rows = frappe.db.sql("SELECT name, item_name, item_group FROM `tabItem` WHERE item_name LIKE %s LIMIT 20", kw, as_dict=True)
        print(f"-- {kw}: {len(rows)}")
        for r in rows:
            print(f"| {r['name']} | {r['item_name']} | {r['item_group']} |")

    # 2) BOM tablosunda %NATUR%
    print("\n## BOM'DA %NATUR%")
    rows = frappe.db.sql("SELECT name, item, item_name FROM `tabBOM` WHERE item_name LIKE '%%NATUR%%' OR description LIKE '%%NATUR%%' LIMIT 20", as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['name']} | {r['item']} - {r['item_name']} |")

    # 3) 'ürün ağacı' / 'tree' sayfa ve raporlar
    print("\n## 'AĞAÇ'/'TREE' SAYFA-RAPOR")
    for tbl, cols in [("tabPage", "name, title"), ("tabReport", "name, ref_doctype")]:
        namecol = "name"
        rows = frappe.db.sql(f"SELECT {cols} FROM `{tbl}` WHERE name LIKE '%%AĞAÇ%%' OR name LIKE '%%Agac%%' OR name LIKE '%%Tree%%' OR name LIKE '%%TREE%%'", as_dict=True)
        print(f"-- {tbl}: {len(rows)}")
        for r in rows:
            print(f"| {r} |")

    # 4) Client Script / Server Script içinde
    print("\n## SCRIPT'LERDE 'naturel'")
    for tbl, col in [("tabClient Script", "script"), ("tabServer Script", "script")]:
        try:
            rows = frappe.db.sql(f"SELECT name FROM `{tbl}` WHERE `{col}` LIKE '%%NATUREL%%' LIMIT 10", as_dict=True)
            print(f"| {tbl} | {len(rows)} |")
        except Exception as e:
            print(f"| {tbl} | {str(e)[:40]} |")

    # 5) Mikro tarafı için ipucu: acaba bu isim Mikro'da mı? (kullanıcı Mikro'dan geçiş yaptı)
    # ERPNext'te benzer: 'elma püre' kartı açıklamalarına bakalım
    print("\n## ELMA PÜRE / benzer kartların TAM detayı")
    for kod in ("HME 0001", "HME 0002", "YMM 0007", "HME 0003", "HME 0005"):
        it = frappe.db.sql("SELECT name, item_name, description, item_group, stock_uom FROM `tabItem` WHERE name=%s", kod, as_dict=True)
        for r in it:
            d = (r["description"] or "(boş)").replace("\n", " ")[:120]
            print(f"| {r['name']} | {r['item_name']} | grup={r['item_group']} | açıklama: {d} |")
    return {}