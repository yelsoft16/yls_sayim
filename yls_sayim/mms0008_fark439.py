import frappe


def execute():
    kod = "MMŞ 0008"

    print("== A) SON 15 GÜN SLE ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, creation
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0 AND posting_date >= '2026-09-10'
               ORDER BY posting_date, creation""", kod, as_dict=True):
        print("  S|", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|q=", r["actual_qty"], "|sonra=", r["qty_after_transaction"])

    print("== B) TÜM DN'LER (son 15, durum dahil) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date DESC LIMIT 15""", kod, as_dict=True):
        print("  D|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"],
              "|", (r["customer_name"] or "")[:38], "|qty=", r["qty"])

    print("== C) BUGÜN OLUŞAN/DEGISEN BELGELER ==")
    for dt in ["Delivery Note", "Stock Entry", "Sales Invoice", "Stock Reconciliation"]:
        rr = frappe.db.sql(
            f"""SELECT name, docstatus, modified, modified_by FROM `tab{dt}`
                WHERE modified >= '2026-09-24 00:00:00' ORDER BY modified DESC LIMIT 30""", as_dict=True)
        if rr:
            print(f"-- {dt}")
            for x in rr:
                print("   ", x["name"], "|ds=", x["docstatus"], "|", x["modified"], "|", x["modified_by"])

    print("== D) 439 ARAMA ==")
    for dt, kol in [("Stock Ledger Entry", "actual_qty"), ("Delivery Note Item", "qty"),
                    ("Sales Invoice Item", "qty"), ("Stock Entry Detail", "qty"),
                    ("Stock Reconciliation Item", "qty"), ("Purchase Receipt Item", "qty"),
                    ("Purchase Invoice Item", "qty")]:
        rr = frappe.db.sql(
            f"""SELECT * FROM `tab{dt}` WHERE item_code=%s AND {kol} IN (439, -439)""", kod, as_dict=True)
        if rr:
            print("  439|", dt, rr)
    # batch_qty=439?
    rr = frappe.db.sql("SELECT name, item FROM `tabBatch` WHERE batch_qty IN (439, -439)")
    print("  BATCH_439|", rr)
    # 439 içeren belgeler
    for dt in ["Delivery Note", "Stock Entry"]:
        rr = frappe.db.sql(
            f"""SELECT name FROM `tab{dt}` WHERE name LIKE '%%439%%'""", as_dict=True)
        if rr:
            print("  BELGE_439|", dt, rr[:5])

    print("== E) SALES INVOICE SATIRLARI (tümü) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, c.qty
               FROM `tabSales Invoice Item` c JOIN `tabSales Invoice` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  I|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|qty=", r["qty"])

    print("== F) DN 00545-00560 İÇERİK ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, c.item_code, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE p.name LIKE 'MAT-DN-2026-0054%%' OR p.name LIKE 'MAT-DN-2026-0055%%'
               ORDER BY p.name""", as_dict=True):
        print("  X|", r["name"], "|ds=", r["docstatus"], "|", (r["customer_name"] or "")[:30],
              "|", r["item_code"], "|qty=", r["qty"])

    print("== G) BATCH DETAY ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, sbe.qty, sabb.voucher_no, sabb.voucher_type, sabb.docstatus
               FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 25""", kod, as_dict=True):
        print("  B|", r["voucher_no"], "|", r["voucher_type"], "|ds=", r["docstatus"],
              "|batch=", r["batch_no"], "|qty=", r["qty"])