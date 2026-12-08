import frappe


def execute():
    db = frappe.conf.db_name
    # Metin sütunlarını bul
    cols = frappe.db.sql(
        """
        SELECT TABLE_NAME, COLUMN_NAME FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = %s AND DATA_TYPE IN ('varchar', 'text', 'longtext', 'mediumtext')
          AND (COLUMN_NAME LIKE '%%name%%' OR COLUMN_NAME LIKE '%%description%%' OR COLUMN_NAME LIKE '%%remark%%'
               OR COLUMN_NAME LIKE '%%title%%' OR COLUMN_NAME LIKE '%%label%%' OR COLUMN_NAME LIKE '%%note%%'
               OR COLUMN_NAME LIKE '%%desc%%' OR COLUMN_NAME LIKE '%%explanation%%')
        """, db, as_dict=True)
    print(f"taranacak sütun: {len(cols)}")
    bulunan = []
    for c in cols:
        t, col = c["TABLE_NAME"], c["COLUMN_NAME"]
        if t.startswith("_") or "view" in t.lower():
            continue
        try:
            rows = frappe.db.sql(
                f"SELECT COUNT(*) c FROM `{t}` WHERE `{col}` LIKE '%%NATUREL%%'", as_dict=True)
            n = rows[0]["c"]
            if n:
                bulunan.append((t, col, n))
        except Exception:
            pass

    print(f"\n## 'NATUREL' BULUNAN SÜTUNLAR: {len(bulunan)}")
    for t, col, n in bulunan:
        print(f"| {t}.{col} | {n} |")
        ornek = frappe.db.sql(f"SELECT * FROM `{t}` WHERE `{col}` LIKE '%%NATUREL%%' LIMIT 3", as_dict=True)
        for r in ornek:
            keys = {k: str(v)[:60] for k, v in r.items() if v and k in ("name", col, "parent", "item", "item_code", "item_name")}
            print(f"|   örnek: {keys} |")
    return {}