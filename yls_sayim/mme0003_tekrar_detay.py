import frappe


def execute():
    # Şüpheli çiftler: durum + müşteri karşılaştırması
    ciftler = [
        ("MAT-DN-2026-00264", "MAT-DN-2026-00269"),
        ("MAT-DN-2026-00273", "MAT-DN-2026-00273-1"),
        ("MAT-DN-2026-00278", "MAT-DN-2026-00273"),
        ("MAT-DN-2026-00279", "MAT-DN-2026-00276"),
        ("MAT-DN-2026-00402", "MAT-DN-2026-00403"),
        ("MAT-DN-2026-00367", "MAT-DN-2026-00195"),
    ]
    for a, b in ciftler:
        for x in (a, b):
            r = frappe.db.sql(
                """SELECT name, customer_name, posting_date, docstatus, amended_from, is_return,
                          (SELECT GROUP_CONCAT(CONCAT(item_code,' x ',qty) SEPARATOR ' | ')
                           FROM `tabDelivery Note Item` WHERE parent=%s AND item_code='MME 0003') kalemler
                   FROM `tabDelivery Note` WHERE name=%s""",
                (x, x),
                as_dict=True,
            )
            print("DN|", r)
    # 402/403/464 partisinden çıkışlar detayı
    for v in ["MAT-DN-2026-00402", "MAT-DN-2026-00403", "MAT-STE-2026-00464"]:
        st = frappe.db.sql(
            "SELECT name, docstatus, customer_name, posting_date FROM `tabDelivery Note` WHERE name=%s",
            v, as_dict=True) if v.startswith("MAT-DN") else frappe.db.sql(
            "SELECT name, docstatus, stock_entry_type, posting_date FROM `tabStock Entry` WHERE name=%s",
            v, as_dict=True)
        print("EVRAK|", st)