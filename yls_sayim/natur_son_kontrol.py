import frappe


def execute():
    # 1) tabItem TÜM metin sütunlarında NATUR araması
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabItem`", as_dict=True)
    text_cols = [c["Field"] for c in cols if c["Type"].startswith(("varchar", "text", "longtext"))]
    print(f"## tabItem metin sütunları ({len(text_cols)}): {text_cols[:20]}")
    found = []
    for col in text_cols:
        try:
            rows = frappe.db.sql(f"SELECT name, `{col}` FROM `tabItem` WHERE `{col}` LIKE '%%NATUR%%' LIMIT 5", as_dict=True)
            if rows:
                for r in rows:
                    found.append((col, r))
        except Exception:
            pass
    print(f"BULUNAN: {len(found)}")
    for col, r in found:
        print(f"| {col} | {r} |")

    # 2) item_code varyantı: HME kodu dışında ELMA kodu
    print("\n## ELMA KODLU TÜM KARTLAR (kod içinde ELMA)")
    rows = frappe.db.sql("SELECT name, item_name FROM `tabItem` WHERE name LIKE '%%ELMA%%'", as_dict=True)
    for r in rows:
        print(f"| {r['name']} | {r['item_name']} |")

    # 3) BOM Explorer raporu — kullanılabilir mi?
    print("\n## BOM EXPLORER TESTİ")
    try:
        from frappe.desk.query_report import run
        res = run("BOM Explorer", filters={"item_code": "HME 0002", "show_exploded_view": 1})
        rows2 = res.get("result") or []
        cols2 = [c.get("label") for c in (res.get("columns") or [])]
        print(f"sütun: {cols2}")
        print(f"satır: {len(rows2)}")
        for r in rows2[:12]:
            if isinstance(r, list):
                print(f"| {r} |")
    except Exception as e:
        print(f"HATA: {str(e)[:300]}")

    # 4) Manufacturing workspace'te BOM kısayolları
    print("\n## MANUFACTURING WORKSPACE")
    try:
        ws = frappe.get_doc("Workspace", "Manufacturing")
        for s in ws.shortcuts:
            print(f"| shortcut: {s.label} | {s.type} | {s.link_to} |")
        for l in ws.links:
            print(f"| link: {l.label} | {l.link_type} | {l.link_to} |")
    except Exception as e:
        print(f"hata: {e}")
    return {}