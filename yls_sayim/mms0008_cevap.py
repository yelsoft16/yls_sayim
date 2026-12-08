import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) TÜM AKTİF SLE — KRONOLOJİK + BAKİYE ==")
    rows = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction
           FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
           ORDER BY posting_date, posting_time, creation""", kod, as_dict=True)
    kum = 0
    for r in rows:
        kum += r["actual_qty"]
        print("  ", r["posting_date"], "|", r["voucher_type"][:12], "|", r["voucher_no"], "|",
              r["actual_qty"], "|", kum)
    print("HAREKET|", len(rows), "|SON|", kum)

    print("== 2) PARTİ BAZINDA NET ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, SUM(sbe.qty) q, COUNT(*) c FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.item_code=%s AND sabb.docstatus=1 GROUP BY sbe.batch_no""", kod, as_dict=True):
        print("  ", r["batch_no"], "=", r["q"], "(", r["c"], "satır)")

    print("== 3) RECO SATIRLARI ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.docstatus, c.qty, c.batch_no, c.current_qty
               FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  ", r)

    print("== 4) PR SATIRLARI ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.posting_date, p.supplier_name, p.docstatus, c.qty, c.batch_no, LEFT(p.remarks,80) rm
               FROM `tabPurchase Receipt Item` c JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  ", r)

    print("== 5) AÇIK SİPARİŞLER ==")
    tot = 0
    for r in frappe.db.sql(
            """SELECT so.name, so.customer_name, so.status, soi.qty, soi.delivered_qty
               FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
               WHERE soi.item_code=%s AND so.docstatus=1 AND so.status NOT IN ('Closed','Completed')""",
            kod, as_dict=True):
        tot += (r["qty"] or 0) - (r["delivered_qty"] or 0)
        print("  ", r["name"], "|", (r["customer_name"] or "")[:30], "|", r["status"],
              "|", r["qty"], "|sevk=", r["delivered_qty"])
    print("  ACIK_TOPLAM|", tot)

    print("== 6) 228-230 ARASI HAREKETLER ==")
    for dt, child in [("Stock Entry", "Stock Entry Detail"), ("Delivery Note", "Delivery Note Item"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Purchase Receipt", "Purchase Receipt Item")]:
        r = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND ABS(c.qty) BETWEEN 228 AND 230""", kod, as_dict=True)
        if r:
            print(f"  {dt}|", [(x["name"], x["docstatus"], x["qty"]) for x in r])
    r = frappe.db.sql(
        """SELECT sbe.batch_no, sbe.qty, sabb.voucher_no, sabb.docstatus FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.batch_no LIKE 'MMŞ 0008%%' AND ABS(sbe.qty) BETWEEN 228 AND 230""", as_dict=True)
    print("  SBE|", r)

    print("== 7) DN ÖZET (docstatus bazında) ==")
    for st in [0, 1, 2]:
        r = frappe.db.sql(
            """SELECT COALESCE(SUM(c.qty),0) q, COUNT(*) c FROM `tabDelivery Note Item` c
               JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=%s""", (kod, st), as_dict=True)
        print("  ds", st, "|", r)

    print("== 8) MERTEKİN ZİNCİRİ ==")
    print("  DN|", frappe.db.sql(
        """SELECT p.name, p.posting_date, p.docstatus, c.qty FROM `tabDelivery Note Item` c
           JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE c.item_code=%s AND p.customer_name LIKE '%%MERTEK%%'""", kod, as_dict=True))
    print("  SI|", frappe.db.sql(
        """SELECT p.name, p.posting_date, p.docstatus, p.is_return, p.update_stock, c.qty
           FROM `tabSales Invoice Item` c JOIN `tabSales Invoice` p ON p.name=c.parent
           WHERE c.item_code=%s AND p.customer_name LIKE '%%MERTEK%%'""", kod, as_dict=True))

    print("== 9) BUGÜNKÜ BELGELER (STE-708, PRE-196) ==")
    print("  STE708|", frappe.db.sql(
        """SELECT item_code, qty, s_warehouse, t_warehouse FROM `tabStock Entry Detail`
           WHERE parent='MAT-STE-2026-00708'""", as_dict=True))
    print("  PRE196|", frappe.db.sql(
        """SELECT item_code, qty FROM `tabPurchase Receipt Item`
           WHERE parent='MAT-PRE-2026-00196'""", as_dict=True))

    print("== 10) SON 30 GÜN MMŞ 0008 İÇEREN VERSİYONLAR ==")
    for r in frappe.db.sql(
            """SELECT name, ref_doctype, docname, creation FROM `tabVersion`
               WHERE creation >= '2026-09-01' AND data LIKE '%%MMŞ 0008%%'
               ORDER BY creation DESC LIMIT 15""", as_dict=True):
        print("  V|", r["creation"], "|", r["ref_doctype"], "|", r["docname"])