import frappe


def execute():
    # AMB 00075 (AMBALAJ grubu aktif 5/1 kapak) depo kalıbı
    b = frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='AMB 00075' AND actual_qty!=0",
        as_dict=True,
    )
    print("BIN_00075|", b)
    d = frappe.db.sql(
        "SELECT default_warehouse FROM `tabItem Default` WHERE parent='AMB 00075'",
        as_dict=True,
    )
    print("DEFAULT_00075|", d)

    # Açık iş emirleri (bu 3 BOM'u kullanan)
    wo = frappe.db.sql(
        """SELECT name, status, docstatus, qty, produced_qty, bom_no
           FROM `tabWork Order`
           WHERE bom_no IN ('BOM-MMV 0004-001','BOM-MMŞ 0011-001','BOM-MMŞ 0004-001')
             AND docstatus < 2
        """,
        as_dict=True,
    )
    print("ACIK_WO|", wo)

    # Örnek: çift satırlı Material Transfer fişi (partili) — yapı örneği
    ornek = frappe.db.sql(
        """SELECT name, stock_entry_type, purpose FROM `tabStock Entry`
           WHERE stock_entry_type='Material Transfer' AND docstatus=1
           ORDER BY creation DESC LIMIT 5""",
        as_dict=True,
    )
    print("ORN_MT|", ornek)
    for o in ornek[:2]:
        det = frappe.db.sql(
            """SELECT item_code, s_warehouse, t_warehouse, qty, batch_no, serial_and_batch_bundle
               FROM `tabStock Entry Detail` WHERE parent=%s""",
            o.name,
            as_dict=True,
        )
        print("ORN_SATIR|", o.name, "|", det)