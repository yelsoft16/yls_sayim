import frappe

KODLAR = ["AMB 0104", "AMB 0118", "AMB 0119", "AMB 0093"]


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) '-20260430' formatlı parti kartları (mevcut desen) ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE name LIKE 'AMB %-20260430' ORDER BY name LIMIT 40""", as_dict=True):
        print("  ", r["name"], "| item:", r["item"], "| qty:", r["batch_qty"],
              "|", str(r["creation"])[:16], "|", r["owner"])

    print()
    print("== 2) Toplam '-20260430' ve başka formatlar ==")
    print("  -20260430:", frappe.db.sql(
        "SELECT COUNT(*) n FROM `tabBatch` WHERE name LIKE '%-20260430'")[0][0])
    for r in frappe.db.sql(
            """SELECT name FROM `tabBatch` WHERE name NOT LIKE '%-20260430'
               AND item LIKE 'AMB %' ORDER BY creation DESC LIMIT 30""", as_dict=True):
        print("  DIGER|", r["name"])

    print()
    print("== 3) Bu 4 ürünün kodu ile oluşturulmuş kart var mı (kesin) ==")
    for kod in KODLAR:
        rows = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE item=%s", kod, as_dict=True)
        print("  ", kod, "->", rows)

    print()
    print("== 4) Dünkü işlemlerimizin parti kartları — creation detayı ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, manufacturing_date, expiry_date, creation, owner
               FROM `tabBatch` WHERE item IN ('AMB 0005','AMB 0089') ORDER BY creation DESC LIMIT 10""",
            as_dict=True):
        print("  ", r)

    print()
    print("== 5) has_batch_no=1 olan AMB ürünleri (partili etiketler) ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, modified FROM `tabItem`
               WHERE name LIKE 'AMB %' AND has_batch_no=1 AND disabled=0
               ORDER BY modified DESC LIMIT 30""", as_dict=True):
        print("  ", r["name"], "|", (r["item_name"] or "")[:45], "|", str(r["modified"])[:16])

    print()
    print("== 6) AMB 0118 — iptal/amended SE detay ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, owner, creation, amended_from FROM `tabStock Entry`
               WHERE name LIKE 'MAT-STE-2026-00381%' OR name LIKE 'MAT-STE-2026-00382%'""",
            as_dict=True):
        print("  ", r)

    print()
    print("== 7) Açık bekleyen: bu ürünler için depo işlemi planı ==")
    print("  11:30 taslak PR (MAT-PRE-2026-00197): 4 ürün, 5000 adet toplam")
    print("  AMB 0104 stok: 0 | AMB 0118: 1.25 | AMB 0119: 631 | AMB 0093: 963")

    print()
    print("== 8) Stock Settings: batch serisi ==")
    for f in ["enable_serial_and_batch_no_for_item", "disable_serial_no_and_batch_selector",
              "auto_create_serial_and_batch_bundle_for_outward"]:
        try:
            print("  ", f, "=", frappe.db.get_single_value("Stock Settings", f))
        except Exception as e:
            print("  ", f, "ERR", repr(e)[:80])

    print()
    print("== 9) Item ayarları: 4 ürün ==")
    for kod in KODLAR:
        d = frappe.db.get_value("Item", kod,
            ["has_batch_no", "create_new_batch", "batch_number_series", "has_serial_no",
             "valuation_rate", "last_purchase_rate"], as_dict=True)
        print("  ", kod, "->", d)