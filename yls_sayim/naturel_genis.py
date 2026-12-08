import frappe


def execute():
    # 1) TÜM tablolarda 'naturel' kelimesi (geniş)
    print("## ITEM TABLOSUNDA 'NATUREL' (ad/kod/açıklama)")
    for cond, tbl in [
        ("item_name LIKE '%%NATUREL%%'", "tabItem"),
        ("item_code LIKE '%%NATUREL%%'", "tabItem"),
        ("description LIKE '%%NATUREL%%'", "tabItem"),
    ]:
        rows = frappe.db.sql(f"SELECT name, item_name, item_group, description FROM `{tbl}` WHERE {cond} LIMIT 30", as_dict=True)
        print(f"-- {cond}: {len(rows)}")
        for r in rows:
            d = (r.get("description") or "")[:80].replace("\n", " ")
            print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {d} |")

    # 2) BOM tablosunda
    print("\n## BOM TABLOSUNDA 'NATUREL'")
    rows = frappe.db.sql(
        "SELECT name, item, item_name, docstatus, description FROM `tabBOM` WHERE item_name LIKE '%%NATUREL%%' OR description LIKE '%%NATUREL%%' LIMIT 30", as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['name']} | {r['item']} - {r['item_name']} | ds={r['docstatus']} | {(r['description'] or '')[:60]} |")

    # 3) BOM Item satırlarında
    print("\n## BOM ITEM SATIRLARINDA 'NATUREL'")
    rows = frappe.db.sql(
        "SELECT parent, item_code, item_name, description, qty, uom FROM `tabBOM Item` WHERE item_name LIKE '%%NATUREL%%' OR description LIKE '%%NATUREL%%' LIMIT 30", as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['parent']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} | {(r['description'] or '')[:60]} |")

    # 4) 'naturel' geçen TÜM doküman tabloları (genel LIKE taraması - bilinen tablolar)
    print("\n## DİĞER TABLOLARDA 'NATUREL'")
    for tbl, cols in [
        ("tabItem Barcode", "barcode"),
        ("tabItem Alternative", "alternative_item_name"),
        ("tabWork Order", "production_item"),
        ("tabStock Entry Detail", "item_name"),
        ("tabPurchase Invoice Item", "item_name"),
        ("tabSales Invoice Item", "item_name"),
        ("tabItem Customer Detail", "ref_code"),
    ]:
        try:
            tname = tbl.split(" ")[0]
            q = f"SELECT COUNT(*) c FROM `{tbl.replace(' ', '` `', 1).replace(' ', '', 1) if False else tbl.split(' ')[0]}` WHERE `{cols}` LIKE '%%NATUREL%%'" if False else None
            q2 = f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{cols}` LIKE '%%NATUREL%%'"
            c = frappe.db.sql(q2, as_dict=True)[0]["c"]
            if c:
                print(f"| {tbl}.{cols} | {c} |")
        except Exception as e:
            print(f"| {tbl} | hata: {str(e)[:60]} |")

    # 5) Belki "NATUREL" bir operasyon veya kalite kontrol?
    print("\n## OPERASYON/İŞ İSTASYONU vs")
    for tbl, col in [("tabOperation", "description"), ("tabWorkstation", "description"), ("tabBOM Operation", "description"), ("tabItem Quality Inspection Parameter", "specification")]:
        try:
            c = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{col}` LIKE '%%NATUREL%%'", as_dict=True)[0]["c"]
            print(f"| {tbl}.{col} | {c} |")
        except Exception as e:
            print(f"| {tbl} | {str(e)[:50]} |")
    return {}