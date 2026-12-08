import frappe


def execute():
    # KİRAZ / VİŞNE / ŞEFTALİ / BİBER kartları — mamul + hammadde
    for kw in ("KİRAZ", "VİŞNE", "ŞEFTALİ", "BİBER"):
        rows = frappe.db.sql(
            """
            SELECT name, item_name, item_group, stock_uom, disabled
            FROM `tabItem`
            WHERE item_name LIKE %(kw)s
            ORDER BY item_group, name
            """,
            {"kw": f"%{kw}%"},
            as_dict=True,
        )
        print(f"\n## '{kw}' KARTLARI: {len(rows)}")
        for r in rows:
            print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")

    # SOLÜSYON kartları
    s = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem` WHERE item_name LIKE '%%SOLÜSYON%%'
        ORDER BY item_group, name
        """,
        as_dict=True,
    )
    print(f"\n## 'SOLÜSYON' KARTLARI: {len(s)}")
    for r in s:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")
    return {}