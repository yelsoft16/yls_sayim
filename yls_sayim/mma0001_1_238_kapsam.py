import frappe


def execute():
    # 1) Genel: "238/1" içeren tüm partiler
    p238 = frappe.db.sql(
        """
        SELECT name, item, batch_qty, reference_name
        FROM `tabBatch`
        WHERE name LIKE %(a)s OR name LIKE %(b)s
        ORDER BY item, name
        """,
        {"a": "%238/1%", "b": "%238 1%"},
        as_dict=True,
    )
    print(f"238_1_BATCH|{len(p238)}")
    for b in p238:
        print(f"B|{b.name}|item={b.item}|qty={b.batch_qty}|ref={b.reference_name or '-'}")

    # 2) MMA 0001-1'in tüm partileri
    b_all = frappe.db.sql(
        """
        SELECT name, batch_qty, reference_name, creation
        FROM `tabBatch`
        WHERE item='MMA 0001-1'
        ORDER BY creation
        """,
        as_dict=True,
    )
    print(f"MMA0001_1_TUM_PARTILER|{len(b_all)}")
    for b in b_all:
        print(f"B|{b.name}|qty={b.batch_qty}|ref={b.reference_name or '-'}|created={b.creation}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")