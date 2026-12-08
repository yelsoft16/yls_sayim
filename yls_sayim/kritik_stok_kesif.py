import frappe


def execute():
    # 1) ERPNext'te tanımlı yeniden sipariş seviyeleri var mı?
    for tbl in ["tabItem Reorder", "tabBin"]:
        cols = frappe.db.sql(f"SHOW TABLES LIKE '{tbl}'", as_dict=True)
        print(f"{tbl} mevcut: {bool(cols)}")
    has_reorder = bool(frappe.db.sql("SHOW TABLES LIKE 'tabItem Reorder'", as_dict=True))
    if has_reorder:
        cols = frappe.db.sql("SHOW COLUMNS FROM `tabItem Reorder`", as_dict=True)
        print("Item Reorder sütunları:", [c["Field"] for c in cols])
        n = frappe.db.sql("SELECT COUNT(*) c FROM `tabItem Reorder`", as_dict=True)
        print("Item Reorder kayıt sayısı:", n[0]["c"])
        ornek = frappe.db.sql("SELECT * FROM `tabItem Reorder` LIMIT 10", as_dict=True)
        for r in ornek:
            print("  ", r)
    # 2) Bin'de reorder alanı var mı?
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabBin`", as_dict=True)
    print("\nBin sütunları:", [c["Field"] for c in cols])
    # 3) Negatif stoklar (genel kritik gösterge)
    neg = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty, b.stock_uom,
               b.valuation_rate, b.stock_value
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty < 0
        ORDER BY b.actual_qty ASC
        LIMIT 50
        """,
        as_dict=True,
    )
    print(f"\n## NEGATİF STOKLU KAYITLAR: {len(neg)}")
    for r in neg:
        print(f"| {r['item_code']} - {r['item_name']} | {r['item_group']} | {r['warehouse']} | {float(r['actual_qty']):,.2f} {r['stock_uom']} |")
    return {"reorder_tablo": has_reorder, "negatif": len(neg)}