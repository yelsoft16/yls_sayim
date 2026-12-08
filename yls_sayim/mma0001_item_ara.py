import frappe


def execute():
    # "MMa 0001" / "MMV 0001" benzeri ürün çiftlerini bul
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, disabled, is_stock_item
        FROM `tabItem`
        WHERE name LIKE %(a)s OR name LIKE %(b)s OR name LIKE %(c)s
        ORDER BY name
        """,
        {"a": "MM%0001%", "b": "MM%0001-1%", "c": "MMV%"},
        as_dict=True,
    )
    print(f"ITEM_SAYISI|{len(items)}")
    for it in items:
        print(f"ITEM|{it.name}|{it.item_name}|grup={it.item_group}|disabled={it.disabled}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")