import frappe


def execute():
    kod = "MMŞ 0008"

    print("== A) TÜM SLE HAREKETLERİ (iptal dahil) ==")
    rows = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction,
                  warehouse, batch_no, is_cancelled, voucher_detail_no, creation
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s ORDER BY posting_date, creation""", kod, as_dict=True)
    aktif = iptal = 0.0
    for r in rows:
        if r["is_cancelled"]:
            iptal += r["actual_qty"]
        else:
            aktif += r["actual_qty"]
        print(" |", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|q=", r["actual_qty"], "|sonra=", r["qty_after_transaction"],
              "|", r["warehouse"][:18], "|b=", (r["batch_no"] or "-")[:22],
              "|iptal=", r["is_cancelled"])
    print("SLE_SATIR|", len(rows), "|AKTIF_TOPLAM|", aktif, "|IPTAL_TOPLAM|", iptal)

    print()
    print("== B) STOCK RECONCILIATION SATIRLARI (hepsi) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, c.qty, c.warehouse, c.batch_no, p.purpose
               FROM `tabStock Reconciliation Item` c
               JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  R|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|qty(hedef)=", r["qty"],
              "|", r["warehouse"][:18], "|b=", (r["batch_no"] or "-")[:22])

    print()
    print("== C) PURCHASE RECEIPT SATIRLARI (hepsi) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.supplier, c.qty, c.warehouse, c.batch_no
               FROM `tabPurchase Receipt Item` c
               JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  P|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|", (r["supplier"] or "")[:30],
              "|qty=", r["qty"], "|", r["warehouse"][:18], "|b=", (r["batch_no"] or "-")[:22])

    print()
    print("== D) DELIVERY NOTE SATIRLARI (taslak/iptal dahil) ==")
    tot1 = 0.0
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, p.is_return,
                      c.qty, c.batch_no
               FROM `tabDelivery Note Item` c
               JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        if r["docstatus"] == 1:
            tot1 += r["qty"]
        print("  D|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"],
              "|ret=", r["is_return"], "|", (r["customer_name"] or "")[:32], "|qty=", r["qty"])
    print("DN_DS1_ITEM_TOPLAM|", tot1)

    print()
    print("== E) STOCK ENTRY SATIRLARI (hepsi) ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.stock_entry_type, c.qty, c.s_warehouse, c.t_warehouse
               FROM `tabStock Entry Detail` c
               JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code=%s ORDER BY p.posting_date""", kod, as_dict=True):
        print("  S|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|", r["stock_entry_type"],
              "|qty=", r["qty"], "|", (r["s_warehouse"] or "-")[:16], "->", (r["t_warehouse"] or "-")[:16])

    print()
    print("== F) PARTİ BAZINDA GÜNCEL STOK (SABB) ==")
    toplam = 0.0
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, SUM(sbe.qty) qty
               FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.item_code=%s AND sabb.docstatus=1
               GROUP BY sbe.batch_no ORDER BY sbe.batch_no""", kod, as_dict=True):
        toplam += r["qty"]
        print("  B|", r["batch_no"], "=", r["qty"])
    print("SABB_TOPLAM|", toplam)

    print()
    print("== G) 439 ARAŞTIRMASI ==")
    for q in [439, 448, 240, 199, 200, 60, 150, 90]:
        pass
    # DN ve diğer belgelerde 439 geçen var mı
    for dt, kol in [("Delivery Note Item", "qty"), ("Stock Reconciliation Item", "qty"),
                    ("Purchase Receipt Item", "qty"), ("Stock Entry Detail", "qty")]:
        rr = frappe.db.sql(
            f"""SELECT parent, {kol} FROM `tab{dt}` WHERE item_code=%s AND {kol} IN (439,439.0)""",
            kod, as_dict=True)
        if rr:
            print("  439_BULUNDU|", dt, rr)