import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) 12:10 SONRASI TUM HATALAR")
    rows = frappe.db.sql(
        """SELECT creation, method, LEFT(REPLACE(error, '\\n', ' | '), 1500) e
           FROM `tabError Log` WHERE creation >= '2026-09-28 12:10:00'
           ORDER BY creation DESC LIMIT 40""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        print("E|", r["creation"], "|", (r["method"] or "")[:65])
        print("    ", r["e"][:450])

    print("== B) 25.09 22:25-23:00 HATALAR")
    rows2 = frappe.db.sql(
        """SELECT creation, method, LEFT(REPLACE(error, '\\n', ' | '), 900) e
           FROM `tabError Log` WHERE creation >= '2026-09-25 22:25:00' AND creation <= '2026-09-25 23:05:00'
           ORDER BY creation DESC LIMIT 40""", as_dict=True)
    for r in rows2:
        print("E|", r["creation"], "|", (r["method"] or "")[:65])
        print("    ", r["e"][:380])

    print("== C) 12:05 SONRASI DEGISEN BELGELER")
    for dt in ["Stock Entry", "Batch", "Stock Reconciliation", "Material Request", "Work Order",
               "Item", "Serial and Batch Bundle", "Purchase Receipt", "Delivery Note"]:
        try:
            rr = frappe.db.sql(
                f"""SELECT name, modified, modified_by, docstatus FROM `tab{dt}`
                    WHERE modified >= '2026-09-28 12:05:00' ORDER BY modified DESC LIMIT 25""",
                as_dict=True)
            if rr:
                print(f"MOD_{dt}|")
                for x in rr:
                    print("   ", x["name"], "|", x["modified"], "|", x["modified_by"], "|ds=", x["docstatus"])
        except Exception as ex:
            print(f"MOD_{dt}_HATA|", repr(ex))

    print("== D) YMM 0012 PARTI SON DURUM")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation, modified, modified_by
               FROM `tabBatch` WHERE item='YMM 0012' ORDER BY creation""", as_dict=True):
        print("  B|", r)
    print("  BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND actual_qty != 0", as_dict=True))

    print("== E) STE-00694 SON DURUM")
    print(frappe.db.sql(
        """SELECT name, docstatus, purpose, modified, modified_by FROM `tabStock Entry`
           WHERE name='MAT-STE-2026-00694'""", as_dict=True))

    print("== F) 12:05 SONRASI YORUMLAR")
    cm = frappe.db.sql(
        """SELECT creation, owner, reference_doctype, reference_name, LEFT(content, 200) c
           FROM `tabComment` WHERE creation >= '2026-09-28 12:05:00'
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    for x in cm:
        print("   C|", x["creation"], "|", x["owner"], "|", x["reference_doctype"], x["reference_name"],
              "|", (x["c"] or "").replace("\n", " ")[:130])