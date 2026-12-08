import frappe


def execute():
    # Tedarikçi adayları: BASRİ / BASRI
    supp = frappe.db.sql(
        """
        SELECT name, supplier_name, supplier_group, disabled
        FROM `tabSupplier`
        WHERE name LIKE %(a)s OR name LIKE %(b)s OR supplier_name LIKE %(a)s OR supplier_name LIKE %(b)s
        ORDER BY name
        """,
        {"a": "%BASR%", "b": "%başr%"},
        as_dict=True,
    )
    print(f"TEDARIKCI|{len(supp)}")
    for s in supp:
        print(f"SUP|{s.name}|{s.supplier_name}|grup={s.supplier_group}|disabled={s.disabled}")

    # Armut hammadde ürünleri
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE (name LIKE 'HMA%' OR item_name LIKE '%%ARMUT%%' OR name LIKE '%%ARMUT%%')
        ORDER BY item_group, name
        """,
        as_dict=True,
    )
    print(f"ARMUT_URUN|{len(items)}")
    for it in items:
        print(f"ITEM|{it.name}|{it.item_name}|grup={it.item_group}|uom={it.stock_uom}|disabled={it.disabled}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")