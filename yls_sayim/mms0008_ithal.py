import frappe


def execute():
    print("NOW|", frappe.utils.now())
    kod = "MMŞ 0008"

    print("== 1) İKİ İTHAL PR — TAM DETAY ==")
    for nm in ["MAT-PRE-2026-00020", "MAT-PRE-2026-00081"]:
        h = frappe.db.sql(
            """SELECT name, supplier, supplier_name, posting_date, docstatus, remarks, owner, creation,
                      grand_total, total_qty
               FROM `tabPurchase Receipt` WHERE name=%s""", nm, as_dict=True)
        print("--", nm, "|", h)
        it = frappe.db.sql(
            """SELECT item_code, qty, uom, rate, amount FROM `tabPurchase Receipt Item`
               WHERE parent=%s""", nm, as_dict=True)
        for r in it:
            print("   IT|", r["item_code"], "|qty=", r["qty"], r["uom"], "|rate=", r["rate"], "|amount=", r["amount"])

    print()
    print("== 2) BU SEFERLE İLGİLİ PURCHASE ORDER / PI ==")
    for r in frappe.db.sql(
            """SELECT name, supplier, supplier_name, transaction_date, docstatus, status, grand_total, owner
               FROM `tabPurchase Order` WHERE creation >= '2026-05-01'
                 AND (name LIKE '%%0044%%' OR name LIKE '%%0045%%' OR name LIKE '%%0046%%' OR name LIKE '%%0047%%')
               ORDER BY name""", as_dict=True):
        print("  PO|", r["name"], "|", (r["supplier_name"] or r["supplier"])[:35], "|ds=", r["docstatus"],
              "|", r["status"], "|total=", r["grand_total"])

    print()
    print("== 3) MMŞ 0008 SATIRLI SATIN ALMA (PO/PI) ==")
    for dt, child in [("Purchase Order", "Purchase Order Item"), ("Purchase Invoice", "Purchase Invoice Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, c.qty, c.rate FROM `tab{child}` c
                JOIN `tab{dt}` p ON p.name=c.parent WHERE c.item_code=%s""", kod, as_dict=True)
        print(f"  {dt}|", [(r["name"], r["docstatus"], r["qty"]) for r in rows])

    print()
    print("== 4) PR LARA YAPILAN YORUMLAR ==")
    for nm in ["MAT-PRE-2026-00020", "MAT-PRE-2026-00081"]:
        cm = frappe.db.sql(
            """SELECT owner, creation, LEFT(content,200) c FROM `tabComment`
               WHERE reference_doctype='Purchase Receipt' AND reference_name=%s ORDER BY creation""",
            nm, as_dict=True)
        print("  ", nm, "|", [(c["owner"], (c["c"] or "")[:80]) for c in cm])

    print()
    print("== 5) 439 FARKI — DENKLEM ==")
    print("  26,044 (giriş) - 19,379 (çıkış) = 6,665")
    print("  Beklenen 6,226 → fark 439")
    print("  Olası kaynaklar (belge bazında): 11,617 | 4,500 | 4,500 | 5,427 (veya fiziki kayıp)")
    print("  4,500 - 439 = 4,061  |  5,427 - 439 = 4,988  |  11,617 - 439 = 11,178")

    print()
    print("== 6) RECO-00006 (11,617) ve RECO-00078 (5,427) REMARKS ==")
    for nm in ["MAT-RECO-2026-00006", "MAT-RECO-2026-00078"]:
        h = frappe.db.sql(
            """SELECT name, posting_date, owner, creation, LEFT(remarks,300) r FROM `tabStock Reconciliation`
               WHERE name=%s""", nm, as_dict=True)
        print("  ", nm, "|", h)

    print()
    print("== 7) İTHALAT FATURALARI (ACC-PINV) — MMŞ 0008 ==")
    rows = frappe.db.sql(
        """SELECT p.name, p.docstatus, p.supplier, p.posting_date, c.qty, c.rate
           FROM `tabPurchase Invoice Item` c JOIN `tabPurchase Invoice` p ON p.name=c.parent
           WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True)
    for r in rows:
        print("  PI|", r["name"], "|ds=", r["docstatus"], "|", (r["supplier"] or "")[:30], "|",
              r["posting_date"], "|qty=", r["qty"], "|rate=", r["rate"])