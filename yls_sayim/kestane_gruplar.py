import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Tüm ürün grupları
    g = frappe.db.sql("SELECT name, parent_item_group, is_group FROM `tabItem Group` ORDER BY name", as_dict=True)
    print(f"## TÜM ÜRÜN GRUPLARI: {len(g)}")
    for r in g:
        print(f"| {r['name']} | üst={r['parent_item_group']} | grup={r['is_group']} |")

    # 2) KESTANE + ŞEKER geçen tüm kartlar (grup bilgisiyle, ticari arama)
    k = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%%KESTANE%%' OR item_name LIKE '%%ŞEKERİ%%' OR item_name LIKE '%%SEKERI%%')
          AND item_group NOT IN ('AMBALAJ')
        ORDER BY item_group, name
        """,
        as_dict=True,
    )
    print(f"\n## KESTANE/ŞEKERİ KARTLARI: {len(k)}")
    for r in k:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")

    # 3) "BÜTÜN" geçen tüm kartlar
    b = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem` WHERE item_name LIKE '%%BÜTÜN%%' OR item_name LIKE '%%BUTUN%%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print(f"\n## 'BÜTÜN' KARTLARI: {len(b)}")
    for r in b:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")
    return {}