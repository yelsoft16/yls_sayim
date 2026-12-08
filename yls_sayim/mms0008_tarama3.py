import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== A) MMŞ 0008 İLE İLGİLİ HATA KAYITLARI (tam) ==")
    for ts in ["2026-09-29 11:48:09.444160", "2026-09-28 17:16:08.625415", "2026-09-28 16:48:02.094288",
               "2026-09-24 12:00:04.681532"]:
        rows = frappe.db.sql("SELECT error FROM `tabError Log` WHERE creation=%s", ts, as_dict=True)
        for r in rows:
            e = r["error"] or ""
            # sadece ilk 3 satır + item/batch izleri
            print("=====", ts)
            print(e[:1200].replace("\n", " | ")[:1200])
            print()

    print("== B) ŞU ANKİ SLE TOPLAMI ==")
    print("SLE_NET|", frappe.db.sql(
        "SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0",
        kod)[0][0])
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty!=0", kod, as_dict=True))

    print("== C) BUGÜN VE DÜN TÜM HAREKETLER ==")
    for r in frappe.db.sql(
            """SELECT posting_date, creation, voucher_type, voucher_no, actual_qty, qty_after_transaction
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND creation >= '2026-09-29 00:00:00'
               ORDER BY creation""", kod, as_dict=True):
        print("  S|", r["posting_date"], "|", r["creation"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|q=", r["actual_qty"], "|sonra=", r["qty_after_transaction"])

    print("== D) 439 GLOBAL ARAMA (tüm belgeler, tüm kalemler) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Material Request", "Material Request Item")]:
        try:
            rows = frappe.db.sql(
                f"""SELECT p.name, c.item_code, c.qty, p.creation FROM `tab{child}` c
                    JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.qty IN (439, 439.0, -439, -439.0) AND p.creation >= '2026-09-01'
                    ORDER BY p.creation DESC LIMIT 15""", as_dict=True)
            if rows:
                print(f"  {dt}|", [(r["name"], r["item_code"], r["qty"], str(r["creation"])[:16]) for r in rows])
        except Exception as ex:
            print(f"  {dt}_HATA|", repr(ex)[:100])

    print("== E) SON 3 GÜN MME/MMŞ KARMA BELGE KONTROLÜ ==")
    # belki yanlış ürüne işlenmiş 439'luk hareket var
    for r in frappe.db.sql(
            """SELECT p.name, c.item_code, c.qty, c.batch_no, p.posting_date
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE p.creation >= '2026-09-25' AND c.item_code LIKE 'MM%%'
               ORDER BY p.creation DESC LIMIT 30""", as_dict=True):
        print("  K|", r["posting_date"], "|", r["name"], "|", r["item_code"], "|qty=", r["qty"],
              "|b=", (r["batch_no"] or "-")[:26])