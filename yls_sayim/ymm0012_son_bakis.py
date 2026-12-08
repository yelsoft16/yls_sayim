import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== YMM 0012 KARTLAR")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation FROM `tabBatch` WHERE item='YMM 0012' ORDER BY creation""",
            as_dict=True):
        refs = frappe.db.sql(
            "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE batch_no=%s", r["name"])[0][0]
        print("  B|", r["name"], "|qty=", r["batch_qty"], "|kullanim=", refs, "|cr=", r["creation"])

    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND actual_qty!=0", as_dict=True))

    print("== SON HATALAR (12:30+)")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error,'\\n',' | '),180) e FROM `tabError Log`
           WHERE creation >= '2026-09-28 12:30:00' ORDER BY creation DESC LIMIT 12""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        print("  E|", r["creation"], "|", r["e"][:150])

    print("== SON DEGISENLER (12:30+)")
    for dt in ["Batch", "Stock Entry"]:
        rr = frappe.db.sql(
            f"""SELECT name, modified, modified_by, docstatus FROM `tab{dt}`
                WHERE modified >= '2026-09-28 12:30:00' ORDER BY modified DESC LIMIT 12""", as_dict=True)
        print(f"MOD_{dt}|", rr)