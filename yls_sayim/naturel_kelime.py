import frappe


def execute():
    # 1) Benzer kelimeler: doğal, natürel, natural, naturel vs
    print("## BENZER YAZIMLAR (item_name)")
    for kw in ("DOĞAL", "DOGAL", "NATÜREL", "NATURAL", "NATÜR", "NATUREL", "ORGANİK", "ENDÜSTRİYEL"):
        c = frappe.db.sql("SELECT COUNT(*) c FROM `tabItem` WHERE item_name LIKE %s", f"%{kw}%", as_dict=True)[0]["c"]
        if c:
            rows = frappe.db.sql("SELECT name, item_name, item_group FROM `tabItem` WHERE item_name LIKE %s LIMIT 10", f"%{kw}%", as_dict=True)
            for r in rows:
                print(f"| {kw} | {r['name']} | {r['item_name']} | {r['item_group']} |")
        else:
            print(f"| {kw} | 0 |")

    # 2) BATCH (parti) isimlerinde
    print("\n## BATCH'LERDE 'NATUREL'")
    b = frappe.db.sql("SELECT name, item, batch_qty FROM `tabBatch` WHERE name LIKE '%%NATUREL%%' OR name LIKE '%%NATÜREL%%' LIMIT 20", as_dict=True)
    print(f"({len(b)})")
    for r in b:
        print(f"| {r['name']} | {r['item']} | {r['batch_qty']} |")

    # 3) ELMA içeren batch'ler
    print("\n## ELMA İÇEREN BATCH'LER (ilk 40)")
    b2 = frappe.db.sql(
        "SELECT name, item FROM `tabBatch` WHERE name LIKE '%%ELMA%%' ORDER BY creation DESC LIMIT 40", as_dict=True)
    print(f"({len(b2)})")
    for r in b2:
        print(f"| {r['name']} | {r['item']} |")

    # 4) BOM açıklamalarında doğal/naturel benzeri
    print("\n## BOM AÇIKLAMALARINDA BENZER KELİMELER")
    for kw in ("DOĞAL", "NATÜREL", "NATUREL"):
        rows = frappe.db.sql("SELECT name, item, item_name FROM `tabBOM` WHERE description LIKE %s LIMIT 10", f"%{kw}%", as_dict=True)
        print(f"| {kw}: {len(rows)} |")
        for r in rows:
            print(f"|   {r['name']} | {r['item']} - {r['item_name']} |")

    # 5) Item açıklamalarında
    print("\n## ITEM AÇIKLAMALARINDA")
    for kw in ("DOĞAL", "NATÜREL", "NATUREL"):
        rows = frappe.db.sql("SELECT name, item_name, LEFT(description, 60) d FROM `tabItem` WHERE description LIKE %s LIMIT 10", f"%{kw}%", as_dict=True)
        print(f"| {kw}: {len(rows)} |")
        for r in rows:
            print(f"|   {r['name']} | {r['item_name']} | {r['d']} |")
    return {}