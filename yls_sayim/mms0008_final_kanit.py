import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "MMŞ 0008"

    print("== 1) MMP 0008 NEDİR? ==")
    for k in ["MMP 0008", "MMP 0002"]:
        r = frappe.db.sql("SELECT name, item_name, item_group FROM `tabItem` WHERE name=%s", k, as_dict=True)
        print("  ", r)

    print()
    print("== 2) İKİ İTHALAT FATURASI DETAY ==")
    for nm in ["ACC-PINV-2026-00339", "ACC-PINV-2026-00608"]:
        h = frappe.db.sql(
            """SELECT name, supplier, supplier_name, posting_date, docstatus, grand_total, owner, creation
               FROM `tabPurchase Invoice` WHERE name=%s""", nm, as_dict=True)
        print("--", nm, "|", h)
        it = frappe.db.sql(
            "SELECT item_code, qty, rate, amount FROM `tabPurchase Invoice Item` WHERE parent=%s", nm, as_dict=True)
        for r in it:
            print("   IT|", r["item_code"], "|qty=", r["qty"], "|rate=", r["rate"])

    print()
    print("== 3) PR-00020 / PR-00081 ↔ PI EŞLEŞMESİ ==")
    for pr, pi in [("MAT-PRE-2026-00020", None), ("MAT-PRE-2026-00081", None)]:
        it = frappe.db.sql(
            "SELECT per_billed, qty FROM `tabPurchase Receipt Item` WHERE parent=%s AND item_code=%s",
            (pr, kod), as_dict=True)
        print("  ", pr, "|per_billed:", it)

    print()
    print("== 4) 4.061 / 4.988 / 11.178 / 6.226 GLOBAL ARAMA ==")
    for val in [4061, 4988, 11178, 6226]:
        hits = []
        for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                          ("Sales Invoice", "Sales Invoice Item"), ("Purchase Receipt", "Purchase Receipt Item"),
                          ("Stock Reconciliation", "Stock Reconciliation Item")]:
            r = frappe.db.sql(
                f"""SELECT p.name, c.item_code FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.qty IN ({val}, -{val}) LIMIT 5""", as_dict=True)
            hits += [(x["name"], x["item_code"]) for x in r]
        print(f"  {val}|", hits if hits else "-")

    print()
    print("== 5) 'MMŞ 0008' HAREKETLERİNDEKİ BATCH DEĞİŞİMİ: 20260430 → DNSP225 ==")
    r = frappe.db.sql(
        """SELECT sabb.voucher_no, sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s AND sabb.docstatus=1
             AND sabb.creation BETWEEN '2026-06-25' AND '2026-07-03'
           ORDER BY sabb.creation""", kod, as_dict=True)
    for x in r:
        print("  ", x["voucher_no"], "|", x["batch_no"], "|", x["qty"])

    print()
    print("== 6) COMMENT: 6.226 VEYA '6226' GEÇEN ==")
    r = frappe.db.sql(
        """SELECT creation, reference_doctype, reference_name, LEFT(content,150) c FROM `tabComment`
           WHERE content LIKE '%%6226%%' OR content LIKE '%%6.226%%' LIMIT 10""", as_dict=True)
    print("  ", r)

    print()
    print("== 7) SON 7 GÜN HAZIR RAPORLAR (depo) ==")
    r = frappe.db.sql(
        """SELECT name, creation, owner, report_name FROM `tabPrepared Report`
           WHERE creation >= '2026-09-28' AND report_name LIKE '%%Stock%%'
           ORDER BY creation DESC LIMIT 10""", as_dict=True)
    print("  ", r)