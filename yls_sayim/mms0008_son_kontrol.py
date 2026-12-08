import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== A) SON 7 GÜN MMŞ 0008 (her statü, her belge) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Sales Invoice", "Sales Invoice Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Purchase Receipt", "Purchase Receipt Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.posting_date, p.modified, c.qty
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND p.modified >= '2026-09-23'
                ORDER BY p.modified DESC""", kod, as_dict=True)
        if rows:
            print(f"-- {dt}")
            for r in rows:
                print("   ", r["name"], "|ds=", r["docstatus"], "|", r["posting_date"],
                      "|mod=", r["modified"], "|qty=", r["qty"])

    print()
    print("== B) 29-30.09 TÜM YENİ DN'LERDE ÜRÜN ÇEŞİTLERİ ==")
    rows = frappe.db.sql(
        """SELECT p.name, p.docstatus, p.modified_by, c.item_code, c.qty
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE p.creation >= '2026-09-29 00:00:00'
           ORDER BY p.name""", as_dict=True)
    print("SATIR|", len(rows))
    for r in rows:
        print("   ", r["name"], "|", r["item_code"], "|qty=", r["qty"], "|", r["modified_by"])

    print()
    print("== C) SON 2 HAFTA TÜM RECO BELGELERİ ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.owner, c.item_code, c.qty, c.batch_no
               FROM `tabStock Reconciliation Item` c JOIN `tabStock Reconciliation` p ON p.name=c.parent
               WHERE p.creation >= '2026-09-15' ORDER BY p.creation DESC LIMIT 60""", as_dict=True):
        print("   ", r["name"], "|ds=", r["docstatus"], "|", r["posting_date"], "|", r["item_code"],
              "|qty=", r["qty"], "|b=", (r["batch_no"] or "-")[:24], "|", r["owner"])

    print()
    print("== D) '6226' RAKAMI GEÇEN BELGELER ==")
    # qty veya rate alanlarında 6226
    for dt, child, kol in [("Delivery Note", "Delivery Note Item", "qty"),
                           ("Stock Entry", "Stock Entry Detail", "qty"),
                           ("Stock Reconciliation", "Stock Reconciliation Item", "qty"),
                           ("Sales Invoice", "Sales Invoice Item", "qty")]:
        rr = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.{kol} FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.{kol} IN (6226, 6226.0, -6226) LIMIT 10""", as_dict=True)
        if rr:
            print(f"  {dt}|", rr)

    print()
    print("== E) BUGÜN VE DÜN DEĞİŞEN MMŞ/MM İÇEREN BELGELER ==")
    for dt in ["Stock Reconciliation", "Delivery Note", "Stock Entry", "Sales Invoice"]:
        rr = frappe.db.sql(
            f"""SELECT name, docstatus, modified, modified_by FROM `tab{dt}`
                WHERE modified >= '2026-09-29 00:00:00' ORDER BY modified DESC LIMIT 25""", as_dict=True)
        print(f"-- {dt}| {len(rr)}")
        for x in rr:
            print("   ", x["name"], "|ds=", x["docstatus"], "|", x["modified"], "|", x["modified_by"])

    print()
    print("== F) DEPO TRANSFERİ / HAMMADDE TARAFI ==")
    print("BIN_TÜM|", frappe.db.sql(
        """SELECT warehouse, actual_qty, reserved_qty, projected_qty FROM `tabBin` WHERE item_code=%s""", kod,
        as_dict=True))