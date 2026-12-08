import frappe


def execute():
    kod = "MMŞ 0008"

    print("== A) BIN TÜM ALANLAR ==")
    for r in frappe.db.sql("SELECT * FROM `tabBin` WHERE item_code=%s", kod, as_dict=True):
        for k, v in r.items():
            if v not in (None, 0, 0.0, "", "MMŞ 0008"):
                print("   ", k, "=", v)

    print()
    print("== B) BENZER ÜRÜN KODLARI (ŞEFTALİ) ==")
    for r in frappe.db.sql(
            """SELECT name, item_name, item_group, disabled, stock_uom FROM `tabItem`
               WHERE item_name LIKE '%%ŞEFTALİ%%' OR name LIKE 'MMS%%' OR name LIKE 'MMŞ%%'
               ORDER BY name""", as_dict=True):
        print("  I|", r["name"], "|", r["item_name"][:60], "|", r["item_group"], "|ds=", r["disabled"])

    print()
    print("== C) SALES ORDER SATIRLARI (MMŞ 0008) ==")
    for r in frappe.db.sql(
            """SELECT soi.parent, so.customer_name, so.status, so.docstatus, so.transaction_date,
                      soi.qty, soi.delivered_qty, soi.billed_qty
               FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
               WHERE soi.item_code=%s ORDER BY so.transaction_date DESC LIMIT 30""", kod, as_dict=True):
        print("  O|", r["transaction_date"], "|", r["parent"], "|ds=", r["docstatus"], "|", r["status"],
              "|", (r["customer_name"] or "")[:32], "|qty=", r["qty"], "|sevk=", r["delivered_qty"])

    print()
    print("== D) RECO-78 DETAY (01.07) ==")
    for r in frappe.db.sql(
            """SELECT c.item_code, c.qty, c.warehouse, c.batch_no, c.current_qty, c.current_batch_no
               FROM `tabStock Reconciliation Item` c
               JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE p.name='MAT-RECO-2026-00078'""", as_dict=True):
        print("  R|", r["item_code"], "|qty=", r["qty"], "|", r["warehouse"], "|b=", r["batch_no"],
              "|current_qty=", r["current_qty"], "|current_b=", r["current_batch_no"])

    print()
    print("== E) PR-00020, PR-00081 DETAY ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.supplier, c.qty, c.batch_no
               FROM `tabPurchase Receipt Item` c JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.name IN ('MAT-PRE-2026-00020','MAT-PRE-2026-00081')""",
            kod, as_dict=True):
        print("  P|", r["name"], "|", r["posting_date"], "|", r["supplier"], "|qty=", r["qty"],
              "|b=", r["batch_no"])

    print()
    print("== F) DNSP225 PARTİ HAREKETLERİ (tam) ==")
    toplam = 0.0
    for r in frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.voucher_type, sabb.docstatus, sbe.qty, sabb.creation,
                      sabb.owner
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no='MMŞ 0008-DNSP225' AND sabb.docstatus=1
               ORDER BY sabb.creation""", as_dict=True):
        toplam += r["qty"]
        print("  B|", r["creation"], "|", r["voucher_no"], "|", r["voucher_type"], "|qty=", r["qty"])
    print("DNSP225_NET|", toplam)

    print()
    print("== G) VERSİYON/KOMENT: 6226 veya 439 geçen ==")
    v = frappe.db.sql(
        """SELECT name, ref_doctype, docname, creation, owner FROM `tabVersion`
           WHERE creation >= '2026-09-20' AND (data LIKE '%%6226%%' OR data LIKE '%%439%%')
           ORDER BY creation DESC LIMIT 20""", as_dict=True)
    print("  V|", v)
    c = frappe.db.sql(
        """SELECT creation, reference_doctype, reference_name, LEFT(content,160) c
           FROM `tabComment` WHERE content LIKE '%%6226%%' OR content LIKE '%%6.226%%'
           ORDER BY creation DESC LIMIT 20""", as_dict=True)
    print("  C|", c)