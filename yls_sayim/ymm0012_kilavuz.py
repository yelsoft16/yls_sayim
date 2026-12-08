import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) BUGUN 'YMM 0012' GECEN TUM HATALAR")
    rows = frappe.db.sql(
        """SELECT creation, method, LEFT(REPLACE(error, '\\n', ' | '), 1200) e
           FROM `tabError Log` WHERE creation >= '2026-09-28 00:00:00'
             AND error LIKE '%%YMM 0012%%' ORDER BY creation DESC LIMIT 20""", as_dict=True)
    print("SAYI|", len(rows))
    for r in rows:
        print("E|", r["creation"], "|", (r["method"] or "")[:70])
        print("   ", r["e"][:700])
        print()

    print("== 2) 'toplu is olamaz' SON 10")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error, '\\n', ' | '), 1600) e
           FROM `tabError Log` WHERE error LIKE '%%toplu iş olamaz%%'
           ORDER BY creation DESC LIMIT 10""", as_dict=True)
    for r in rows:
        print("E|", r["creation"])
        print("   ", r["e"][:800])
        print()

    print("== 3) 25.09 22:30-23:00 'YMM 0012' DETAY")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error, '\\n', ' | '), 2500) e
           FROM `tabError Log` WHERE creation >= '2026-09-25 22:30:00' AND creation <= '2026-09-25 23:00:00'
             AND error LIKE '%%YMM 0012%%' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    for r in rows:
        print("E|", r["creation"])
        print("   ", r["e"][:1400])
        print()

    print("== 4) YMM 0012 BATCH KARTLARI KULLANIM")
    for b in ["2025/1", "2026/8", "2026/9", "YMM 0012-2026/7", "YMM 0012-2026/8", "YMM 0012-2026/9"]:
        sabb = frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.docstatus, sbe.qty FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no=%s""", b, as_dict=True)
        refs = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabStock Entry Detail` WHERE batch_no=%s""", b)[0][0]
        print(f"  [{b}] sabb={sabb} | ste_ref={refs}")