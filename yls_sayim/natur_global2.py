import frappe


def execute():
    db = frappe.conf.db_name
    cols = frappe.db.sql(
        """
        SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND DATA_TYPE IN ('varchar', 'text', 'longtext', 'mediumtext')
        """, db, as_dict=True)
    print(f"taranacak sütun: {len(cols)}")
    patterns = ["%%NATUR%%", "%%NATÜR%%", "%%NATUREL%%", "%%NATÜREL%%"]
    for pat in patterns:
        bulunan = []
        for c in cols:
            t, col = c["TABLE_NAME"], c["COLUMN_NAME"]
            if t.startswith("_"):
                continue
            try:
                n = frappe.db.sql(f"SELECT COUNT(*) c FROM `{t}` WHERE `{col}` LIKE '{pat}'", as_dict=True)[0]["c"]
                if n:
                    bulunan.append((t, col, n))
            except Exception:
                pass
        print(f"\n## '{pat}' BULUNAN: {len(bulunan)} sütun")
        for t, col, n in bulunan[:20]:
            print(f"| {t}.{col} | {n} |")
            ornek = frappe.db.sql(f"SELECT * FROM `{t}` WHERE `{col}` LIKE '{pat}' LIMIT 3", as_dict=True)
            for r in ornek:
                keys = {k: str(v)[:80] for k, v in r.items() if v and k in ("name", col, "parent", "item", "item_code", "item_name", "title")}
                print(f"|   örnek: {keys} |")

    # BOM adında ELMA
    print("\n## BOM ADINDA 'ELMA'")
    b = frappe.db.sql("SELECT name, item, item_name, docstatus FROM `tabBOM` WHERE name LIKE '%%ELMA%%'", as_dict=True)
    for r in b:
        print(f"| {r['name']} | {r['item']} - {r['item_name']} | ds={r['docstatus']} |")

    # Item Variant Attribute'ta NATUREL/ELMA
    print("\n## VARIANT ATTRIBUTE DEĞERLERİ")
    try:
        va = frappe.db.sql("SELECT parent, attribute, attribute_value FROM `tabItem Variant Attribute` WHERE attribute_value LIKE '%%ELMA%%' OR attribute_value LIKE '%%NATUR%%' LIMIT 30", as_dict=True)
        for r in va:
            print(f"| {r['parent']} | {r['attribute']}={r['attribute_value']} |")
    except Exception as e:
        print(f"hata: {e}")
    return {}