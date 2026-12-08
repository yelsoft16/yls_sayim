import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) AYNI ADLI DİĞER ÜRÜN KARTLARI ==")
    rows = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled, has_batch_no FROM `tabItem`
           WHERE item_name LIKE '%%ŞEFTALİ KONSERVESİ 5/1%%' OR item_name LIKE '%%5/1 Kg TNK İTH%%'
           ORDER BY name""", as_dict=True)
    for r in rows:
        bin_ = frappe.db.sql(
            "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0",
            r["name"], as_dict=True)
        print("  I|", r["name"], "|", r["item_name"][:55], "|ds=", r["disabled"], "|BIN=", bin_)

    print()
    print("== 2) 'MMŞ 0008' BENZERİ KODLAR ==")
    rows = frappe.db.sql(
        """SELECT name, item_name, disabled FROM `tabItem`
           WHERE name LIKE 'MMŞ 0008%%' OR name LIKE 'MMS 0008%%' OR name LIKE 'MMŞ 008%%'
              OR name LIKE 'MMŞ 00008%%' ORDER BY name""", as_dict=True)
    for r in rows:
        print("  |", r["name"], "|", r["item_name"], "|ds=", r["disabled"])

    print()
    print("== 3) 439 VEYA 6226 İÇEREN HAREKET — DİĞER ÜRÜNLER ==")
    rows = frappe.db.sql(
        """SELECT item_code, voucher_no, actual_qty FROM `tabStock Ledger Entry`
           WHERE actual_qty IN (439, -439, 6226, -6226) AND is_cancelled=0 LIMIT 30""", as_dict=True)
    print("  SLE|", rows)
    rows = frappe.db.sql(
        """SELECT item_code, parent, qty FROM `tabStock Reconciliation Item`
           WHERE qty IN (439, 6226, -439, -6226) LIMIT 30""", as_dict=True)
    print("  RECO|", rows)

    print()
    print("== 4) BATCH DNSP225 DETAYLI ==")
    rows = frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.voucher_type, sbe.qty, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-DNSP225' AND sabb.docstatus=1
           ORDER BY sabb.creation""", as_dict=True)
    t = 0.0
    for r in rows:
        t += r["qty"]
        print("  |", r["creation"], "|", r["voucher_no"], "|", r["voucher_type"], "|", r["qty"], "|küm=", t)

    print()
    print("== 5) ITEM KARTI: MMŞ 0008 BATCH SERİSİ VE DİĞER ==")
    d = frappe.get_doc("Item", "MMŞ 0008")
    print("  hb=", d.has_batch_no, "|cnb=", d.create_new_batch, "|uom=", d.stock_uom)
    for u in d.uoms:
        print("  UOM|", u.uom, "=", u.conversion_factor)