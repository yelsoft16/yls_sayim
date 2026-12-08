import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "MMŞ 0008"

    print("== 1) MMŞ 0008 DN AİLESİ (amend -1 zinciri) ==")
    for r in frappe.db.sql(
            """SELECT DISTINCT parent FROM `tabDelivery Note Item` WHERE item_code=%s ORDER BY parent""",
            kod, as_dict=True):
        dn = r["parent"]
        ds = frappe.db.get_value("Delivery Note", dn, "docstatus")
        am = frappe.db.get_value("Delivery Note", dn, "amended_from")
        q = frappe.db.sql(
            "SELECT SUM(qty) q FROM `tabDelivery Note Item` WHERE parent=%s AND item_code=%s", (dn, kod))[0][0]
        if am or "-1" in dn or ds != 1:
            print("  DN|", dn, "|ds=", ds, "|amended_from=", am, "|qty=", q)

    print()
    print("== 2) AKTİF SABB BAZINDA PARTİ BAKİYELERİ (docstatus=1) ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, COUNT(*) c, SUM(sbe.qty) q
               FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.item_code=%s AND sabb.docstatus=1
               GROUP BY sbe.batch_no""", kod, as_dict=True):
        print("  B|", r["batch_no"], "|satır=", r["c"], "|NET=", r["q"])

    print()
    print("== 3) İPTAL EDİLMİŞ DN'LER (MMŞ 0008) ==")
    for r in frappe.db.sql(
            """SELECT DISTINCT p.name, p.docstatus, p.posting_date, p.customer_name
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=2 ORDER BY p.posting_date""", kod, as_dict=True):
        print("  X|", r["name"], "|", r["posting_date"], "|", (r["customer_name"] or "")[:35])

    print()
    print("== 4) GLOBAL: 439 GEÇEN TÜM HAREKETLER (her ürün, 01.06'dan) ==")
    for dt, child, kol in [("Delivery Note", "Delivery Note Item", "qty"),
                           ("Sales Invoice", "Sales Invoice Item", "qty"),
                           ("Stock Entry", "Stock Entry Detail", "qty"),
                           ("Purchase Receipt", "Purchase Receipt Item", "qty"),
                           ("Stock Reconciliation", "Stock Reconciliation Item", "qty")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.{kol} FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE ABS(c.{kol}) IN (438.9, 439, 439.0)
                  AND p.creation >= '2026-06-01' LIMIT 20""", as_dict=True)
        if rows:
            print(f"  {dt}|")
            for r in rows:
                print("     ", r["name"], "|", r["item_code"], "|", r[kol])

    print()
    print("== 5) DN-00360 SON DEĞİŞİKLİK KANITI ==")
    for r in frappe.db.sql(
            """SELECT name, creation, owner FROM `tabVersion`
               WHERE ref_doctype='Delivery Note' AND docname='MAT-DN-2026-00360'
                 AND creation >= '2026-09-15' ORDER BY creation""", as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", r["owner"], "|", data[:300].replace("\n", " "))
    print("  AMEND|", frappe.db.sql(
        "SELECT name, amended_from, docstatus FROM `tabDelivery Note` WHERE name LIKE 'MAT-DN-2026-00360%%'",
        as_dict=True))
    print("  MOD|", frappe.db.sql(
        "SELECT name, modified, modified_by FROM `tabDelivery Note` WHERE name='MAT-DN-2026-00360'", as_dict=True))

    print()
    print("== 6) STOK DEĞERİ KONTROLÜ ==")
    print("  Bin değer:", frappe.db.sql(
        "SELECT stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s AND warehouse='Sevkiyat - FURISAN'",
        kod, as_dict=True))
    print("  6665 * 136.496 = ?", 6665 * 136.496148942)
    print("  6226 * 136.496 = ?", 6226 * 136.496148942)