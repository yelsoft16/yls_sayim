import frappe


def execute():
    # 1) AMB 0146 stoğunun olduğu depo ve parti
    bin = frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0146' AND actual_qty!=0",
        as_dict=True,
    )
    print("BIN_0146|", bin)
    bin113 = frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code='AMB 0113' AND actual_qty!=0",
        as_dict=True,
    )
    print("BIN_0113|", bin113)

    # AMB 0146 partileri
    b146 = frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date, expiry_date FROM `tabBatch` WHERE item='AMB 0146'",
        as_dict=True,
    )
    print("BATCH_0146|", b146)
    b113 = frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date, expiry_date FROM `tabBatch` WHERE item='AMB 0113'",
        as_dict=True,
    )
    print("BATCH_0113|", b113)

    # 2) Öğe varsayılan depoları
    for it in ["AMB 0146", "AMB 0113"]:
        d = frappe.db.sql(
            """SELECT parent, company, default_warehouse, expense_account
               FROM `tabItem Default` WHERE parent=%s""",
            it,
            as_dict=True,
        )
        print("ITEM_DEFAULT|", it, "|", d)

    # 3) BOM satırları (AMB 0146/0113 geçen)
    rows = frappe.db.sql(
        """SELECT bi.parent bom, bi.item_code, bi.qty, bi.uom, bi.stock_uom, bi.rate,
                  bom.item finished, bom.is_active, bom.docstatus, bom.creation
           FROM `tabBOM Item` bi
           JOIN `tabBOM` bom ON bom.name=bi.parent
           WHERE bi.item_code IN ('AMB 0146','AMB 0113')
           ORDER BY bom.creation""",
        as_dict=True,
    )
    print("BOM_SATIR|", rows)

    # 4) Açık Work Order'lar AMB 0146 kullanıyor mu (BOM üzerinden)
    wo = frappe.db.sql(
        """SELECT name, status, docstatus, qty, produced_qty
           FROM `tabWork Order` WHERE docstatus<2 AND status NOT IN ('Completed','Closed','Cancelled')
           AND bom IN (SELECT DISTINCT parent FROM `tabBOM Item` WHERE item_code='AMB 0146')
        """,
        as_dict=True,
    )
    print("ACIK_WO|", wo)