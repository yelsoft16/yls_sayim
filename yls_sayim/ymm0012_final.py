import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("---- A) YMM 0012 PARTILERI (guncel)")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation, owner
               FROM `tabBatch` WHERE item='YMM 0012' ORDER BY creation""", as_dict=True):
        print("  B|", r)

    print("---- B) '2026/9' ve benzer adlar KIMDE?")
    for ad in ["2026/9", "YMM 0012-2026/9", "YMM 0012-2026/8", "YMM 0012-2026/7", "2026/8"]:
        v = frappe.db.get_value("Batch", ad, ["item", "batch_qty", "creation"], as_dict=True)
        print("  AD|", repr(ad), "->", v)

    print("---- C) STE-00694 (taslak) guncel")
    d = frappe.db.sql(
        """SELECT name, docstatus, purpose, stock_entry_type, posting_date, modified, modified_by
           FROM `tabStock Entry` WHERE name='MAT-STE-2026-00694'""", as_dict=True)
    print("  STE|", d)

    print("---- D) EN SON 12 HATA (bugun)")
    rows = frappe.db.sql(
        """SELECT creation, method, LEFT(REPLACE(error, '\\n', ' | '), 300) e
           FROM `tabError Log` WHERE creation >= '2026-09-28 00:00:00'
           ORDER BY creation DESC LIMIT 12""", as_dict=True)
    for r in rows:
        print("  E|", r["creation"], "|", (r["method"] or "")[:70])
        print("     ", r["e"][:280])

    print("---- E) bugun YMM 0012 iceren dokumanlar (her statu)")
    for dt, child in [("Stock Entry", "Stock Entry Detail")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.purpose, p.creation, p.owner
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='YMM 0012' AND p.creation >= DATE_SUB(NOW(), INTERVAL 2 DAY)
                ORDER BY p.creation DESC LIMIT 20""", as_dict=True)
        for r in rows:
            print("  D|", r)