import frappe


def execute():
    # "tarçın" ve "elma" içeren ürün kartlarını bul
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, is_stock_item, disabled
        FROM `tabItem`
        WHERE (item_name LIKE %(a)s OR name LIKE %(b)s)
          AND (item_name LIKE %(c)s OR name LIKE %(d)s OR item_name LIKE %(e)s OR name LIKE %(f)s)
          AND disabled=0
        ORDER BY name
        """,
        {
            "a": "%tarçın%", "b": "%tar%",
            "c": "%elma%", "d": "%elma%",
            "e": "%elmalı%", "f": "%elma%",
        },
        as_dict=True,
    )
    print(f"ADAY_SAYISI|{len(items)}")
    for it in items:
        print(f"ITEM|{it.name}|{it.item_name}|grup={it.item_group}|uom={it.stock_uom}|stok={it.is_stock_item}")

    # Daha geniş: sadece "tarçın" geçen tüm aktif ürünler
    items2 = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom
        FROM `tabItem`
        WHERE item_name LIKE %(p)s AND disabled=0
        ORDER BY name
        """,
        {"p": "%tarçın%"},
        as_dict=True,
    )
    print(f"TARcIN_SAYISI|{len(items2)}")
    for it in items2:
        print(f"TAR|{it.name}|{it.item_name}|{it.item_group}|{it.stock_uom}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")