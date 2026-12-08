import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) Son 30 günde oluşturulan partiler (desen) ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE creation >= '2026-09-01' ORDER BY creation DESC LIMIT 40""", as_dict=True):
        print("  ", r["name"], "| item:", r["item"], "| qty:", r["batch_qty"],
              "|", str(r["creation"])[:19], "|", r["owner"])

    print()
    print("== 2) En son oluşturulan 15 parti (tarih ne olursa) ==")
    for r in frappe.db.sql(
            """SELECT name, item, creation, owner FROM `tabBatch` ORDER BY creation DESC LIMIT 15""",
            as_dict=True):
        print("  ", r["name"], "|", str(r["creation"])[:19], "|", r["owner"])

    print()
    print("== 3) AMB 0087/0088/0048 partileri (bizim önceki dönüşümler) ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE item IN ('AMB 0087','AMB 0088','AMB 0048') ORDER BY item, creation DESC""",
            as_dict=True):
        print("  ", r)

    print()
    print("== 4) Ambalaj partileri: mfg/expiry örnek ==")
    for r in frappe.db.sql(
            """SELECT name, manufacturing_date, expiry_date, creation FROM `tabBatch`
               WHERE name LIKE 'AMB %' ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print("  ", r)

    print()
    print("== 5) Dönüştürülen ürünlerin item ayarları (şu an) ==")
    for kod in ["AMB 0002", "AMB 0003", "AMB 0005", "AMB 0089", "AMB 0087", "AMB 0088", "AMB 0048"]:
        d = frappe.db.get_value("Item", kod,
            ["has_batch_no", "create_new_batch", "batch_number_series"], as_dict=True)
        print("  ", kod, "->", d)

    print()
    print("== 6) 4 hedef ürün: kesin durum ==")
    for kod in ["AMB 0104", "AMB 0118", "AMB 0119", "AMB 0093"]:
        d = frappe.db.get_value("Item", kod,
            ["has_batch_no", "create_new_batch", "batch_number_series", "disabled"], as_dict=True)
        bins = frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty FROM `tabBin`
               WHERE item_code=%s AND (actual_qty != 0 OR reserved_qty != 0)""", kod, as_dict=True)
        print("  ", kod, "|", d, "| BIN:", bins)

    print()
    print("== 7) Bu 4 ürün için benzer isimli batch var mı (geniş arama) ==")
    for pat in ["AMB 0104%", "AMB 104%", "AMB 0118%", "AMB 118%",
                "AMB 0119%", "AMB 119%", "AMB 0093%", "AMB 93%"]:
        rows = frappe.db.sql(
            "SELECT name, item FROM `tabBatch` WHERE name LIKE %s LIMIT 5", pat, as_dict=True)
        print("  ", pat, "->", rows if rows else "yok")

    print()
    print("== 8) Global batch series / stock settings ==")
    for f in ["enable_serial_and_batch_no_for_item", "batch_number_series"]:
        try:
            print("  ", f, "=", frappe.db.get_single_value("Stock Settings", f))
        except Exception as e:
            print("  ", f, "ERR", repr(e)[:80])

    print()
    print("== 9) Dünkü dönüşümlerimizin fişleri (referans desen) ==")
    for r in frappe.db.sql(
            """SELECT name, stock_entry_type, owner, creation FROM `tabStock Entry`
               WHERE owner='Administrator' AND creation >= '2026-09-30'
               ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("  ", r)