import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TÜM ŞEFTALİ ÜRÜNLERİNİN GÜNCEL STOĞU ==")
    for r in frappe.db.sql(
            """SELECT name, item_name FROM `tabItem`
               WHERE (item_name LIKE '%%ŞEFTALİ%%' AND item_group='MAMÜL') ORDER BY name""", as_dict=True):
        b = frappe.db.sql(
            """SELECT warehouse, actual_qty FROM `tabBin`
               WHERE item_code=%s AND actual_qty != 0""", r["name"], as_dict=True)
        print("  ", r["name"], "|", r["item_name"][:50], "|", b)

    print()
    print("== 2) GLOBAL: qty IN (6226, -6226) HER ÜRÜN ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.qty IN (6226, 6226.0, -6226) LIMIT 10""", as_dict=True)
        if rows:
            print(f"  {dt}|", [(r["name"], r["item_code"], r["qty"]) for r in rows])
    # Bin ve Batch'te
    print("  BIN|", frappe.db.sql(
        "SELECT item_code, warehouse, actual_qty FROM `tabBin` WHERE actual_qty IN (6226,-6226)", as_dict=True))
    print("  BATCH|", frappe.db.sql(
        "SELECT name, item, batch_qty FROM `tabBatch` WHERE batch_qty IN (6226,-6226)", as_dict=True))
    print("  SBE|", frappe.db.sql(
        "SELECT parent, batch_no, qty FROM `tabSerial and Batch Entry` WHERE qty IN (6226,-6226)", as_dict=True))

    print()
    print("== 3) YORUM/VERSİYON: 6226 veya 6.226 ==")
    r = frappe.db.sql(
        """SELECT creation, reference_doctype, reference_name, LEFT(content,200) c FROM `tabComment`
           WHERE content LIKE '%%6226%%' OR content LIKE '%%6.226%%' LIMIT 10""", as_dict=True)
    print("  Comment|", r)
    r = frappe.db.sql(
        """SELECT creation, docname FROM `tabVersion`
           WHERE data LIKE '%%6226%%' ORDER BY creation DESC LIMIT 10""", as_dict=True)
    print("  Version|", r)
    r = frappe.db.sql(
        """SELECT creation, LEFT(error,150) e FROM `tabError Log`
           WHERE error LIKE '%%6226%%' ORDER BY creation DESC LIMIT 5""", as_dict=True)
    print("  ErrorLog|", r)

    print()
    print("== 4) SBE: qty=229 (MMŞ ailesi) ==")
    r = frappe.db.sql(
        """SELECT sbe.batch_no, sbe.qty, sabb.voucher_no FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
           WHERE sbe.qty IN (229, -229) LIMIT 20""", as_dict=True)
    print("  ", r)

    print()
    print("== 5) ÖZET DOĞRULAMA ==")
    print("  Giren: 11617 + 4500 + 5427 + 4500 = ", 11617 + 4500 + 5427 + 4500)
    print("  Çıkan: 14871 + 4500 + 8 = ", 14871 + 4500 + 8)
    print("  Fark: ", (11617 + 4500 + 5427 + 4500) - (14871 + 4500 + 8))
    print("  Kullanıcı beklentisi: 6226 → Fark: ", (11617 + 4500 + 5427 + 4500) - (14871 + 4500 + 8) - 6226)