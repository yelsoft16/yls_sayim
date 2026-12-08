import frappe


def execute():
    # 1) Kestane ile ilgili tüm ürünler
    kes = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, disabled, has_batch_no
           FROM `tabItem` WHERE item_name LIKE '%%KESTANE%%' OR name LIKE '%%KESTANE%%'
           ORDER BY name""", as_dict=True)
    print("KESTANE_ITEM|", len(kes))
    for r in kes:
        print("  ", r["name"], "|", r["item_name"], "|", r["item_group"], "|disabled=", r["disabled"])

    kodlar = [r["name"] for r in kes]
    if not kodlar:
        return
    ph = ",".join(["%s"] * len(kodlar))

    # 2) DN hareketleri (tüm kestane kodları, tüm zamanlar)
    dn = frappe.db.sql(
        f"""SELECT dni.item_code, DATE_FORMAT(dn.posting_date, '%%Y-%%m') ay, dn.docstatus,
                   SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak
            FROM `tabDelivery Note Item` dni
            JOIN `tabDelivery Note` dn ON dn.name = dni.parent
            WHERE dni.item_code IN ({ph})
            GROUP BY dni.item_code, ay, dn.docstatus ORDER BY ay""", kodlar, as_dict=True)
    print("KESTANE_DN|", len(dn))
    for r in dn:
        print("  ", r["item_code"], "|", r["ay"], "|docstatus=", r["docstatus"], "|qty=", r["qty"], "|evrak=", r["evrak"])

    # 3) SI hareketleri
    si = frappe.db.sql(
        f"""SELECT sii.item_code, DATE_FORMAT(si.posting_date, '%%Y-%%m') ay, si.docstatus,
                   SUM(sii.qty) qty, COUNT(DISTINCT si.name) evrak
            FROM `tabSales Invoice Item` sii
            JOIN `tabSales Invoice` si ON si.name = sii.parent
            WHERE sii.item_code IN ({ph})
            GROUP BY sii.item_code, ay, si.docstatus ORDER BY ay""", kodlar, as_dict=True)
    print("KESTANE_SI|", len(si))
    for r in si:
        print("  ", r["item_code"], "|", r["ay"], "|docstatus=", r["docstatus"], "|qty=", r["qty"], "|evrak=", r["evrak"])

    # 4) SLE (stok hareketleri)
    sle = frappe.db.sql(
        f"""SELECT item_code, voucher_type, voucher_no, SUM(actual_qty) qty,
                   MIN(posting_date) mn, MAX(posting_date) mx, COUNT(*) c
            FROM `tabStock Ledger Entry`
            WHERE item_code IN ({ph}) AND is_cancelled=0
            GROUP BY item_code, voucher_type, voucher_no ORDER BY mn""", kodlar, as_dict=True)
    print("KESTANE_SLE|", len(sle))
    for r in sle:
        print("  ", r["item_code"], "|", r["voucher_type"], "|", r["voucher_no"],
              "|qty=", r["qty"], "|", r["mn"], "->", r["mx"])

    # 5) Bin durumu
    b = frappe.db.sql(
        f"""SELECT item_code, warehouse, actual_qty, valuation_rate FROM `tabBin`
            WHERE item_code IN ({ph}) AND actual_qty != 0""", kodlar, as_dict=True)
    print("KESTANE_BIN|", b)