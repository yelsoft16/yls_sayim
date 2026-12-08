import frappe


def execute():
    # Tüm "elma" içeren aktif stok ürünleri
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, is_stock_item
        FROM `tabItem`
        WHERE (name LIKE %(a)s OR name LIKE %(b)s OR item_name LIKE %(a)s OR item_name LIKE %(b)s)
          AND disabled=0
        ORDER BY name
        """,
        {"a": "%elma%", "b": "%ELMA%"},
        as_dict=True,
    )
    print(f"ELMA_URUN|{len(items)}")
    for it in items:
        print(f"ITEM|{it.name}|{it.item_name}|grup={it.item_group}|uom={it.stock_uom}|stok={it.is_stock_item}")

    # "tarçınlı" geçen hiç (pasifler dahil)
    all_tarcin = frappe.db.sql(
        """
        SELECT name, item_name, disabled
        FROM `tabItem`
        WHERE name LIKE %(a)s OR name LIKE %(b)s OR item_name LIKE %(a)s OR item_name LIKE %(b)s
        """,
        {"a": "%tarçın%", "b": "%TARÇIN%"},
        as_dict=True,
    )
    print(f"TARcIN_TUMU|{len(all_tarcin)}")
    for it in all_tarcin:
        print(f"TAR|{it.name}|{it.item_name}|disabled={it.disabled}")
    print("SONUC|Salt-okuma.")