import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) ACC-SINV-2026-00383 TAM DETAY ==")
    h = frappe.db.sql(
        """SELECT name, customer, customer_name, posting_date, docstatus, is_return, return_against,
                  update_stock, grand_total, base_net_total, owner, creation
           FROM `tabSales Invoice` WHERE name='ACC-SINV-2026-00383'""", as_dict=True)
    print("  HDR|", h)
    it = frappe.db.sql(
        """SELECT item_code, item_name, qty, rate, amount, delivery_note, dn_detail, batch_no, warehouse
           FROM `tabSales Invoice Item` WHERE parent='ACC-SINV-2026-00383'""", as_dict=True)
    for r in it:
        print("  IT|", r)

    print()
    print("== 2) MERTEKİN GIDA TÜM MMŞ 0008 HAREKETLERİ ==")
    print("  DN|", frappe.db.sql(
        """SELECT dn.name, dn.posting_date, dn.docstatus, dni.qty, dni.batch_no
           FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND dn.customer_name LIKE '%%MERTEK%%' ORDER BY dn.posting_date""",
        kod, as_dict=True))
    print("  SI|", frappe.db.sql(
        """SELECT si.name, si.posting_date, si.docstatus, si.is_return, sii.qty
           FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE sii.item_code=%s AND si.customer_name LIKE '%%MERTEK%%' ORDER BY si.posting_date""",
        kod, as_dict=True))

    print()
    print("== 3) 229 / 439 GLOBAL (SO, PO, MR, SI, DN — her statü) ==")
    for dt, child, kol in [("Sales Order", "Sales Order Item", "qty"),
                           ("Purchase Order", "Purchase Order Item", "qty"),
                           ("Material Request", "Material Request Item", "qty"),
                           ("Sales Invoice", "Sales Invoice Item", "qty"),
                           ("Delivery Note", "Delivery Note Item", "qty"),
                           ("Stock Entry", "Stock Entry Detail", "qty"),
                           ("Purchase Receipt", "Purchase Receipt Item", "qty")]:
        rr = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.{kol} FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND c.{kol} IN (229, 439, 210, -229, -439, -210)
                ORDER BY p.creation DESC LIMIT 20""", kod, as_dict=True)
        if rr:
            print(f"  {dt}|")
            for x in rr:
                print("     ", x["name"], "|", x["item_code"], "|", x[kol])

    print()
    print("== 4) TÜM ZAMANLAR — DN MÜŞTERİ TOPLAMLARI vs SI (kontrol) ==")
    print("  DN_TOPLAM|", frappe.db.sql(
        """SELECT SUM(dni.qty) t FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND dn.docstatus=1""", kod)[0][0])
    print("  SI_TOPLAM|", frappe.db.sql(
        """SELECT SUM(sii.qty) t FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE sii.item_code=%s AND si.docstatus=1""", kod)[0][0])

    print()
    print("== 5) SABB'DA 20260430 PARTİSİNDEN ÇIKAN TOPLAM ==")
    print("  ", frappe.db.sql(
        """SELECT SUM(sbe.qty) t, COUNT(*) c FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-20260430' AND sabb.docstatus=1""", as_dict=True))
    print("  ", frappe.db.sql(
        """SELECT SUM(sbe.qty) t, COUNT(*) c FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-DNSP225' AND sabb.docstatus=1""", as_dict=True))

    print()
    print("== 6) HANGİ DN'LERDE 20260430 PARTİSİ KULLANILMIŞ ==")
    for r in frappe.db.sql(
            """SELECT sabb.voucher_no, sabb.voucher_type, sabb.docstatus, sbe.qty, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no='MMŞ 0008-20260430' AND sabb.docstatus=1
               ORDER BY sabb.creation""", as_dict=True):
        print("  ", r["creation"], "|", r["voucher_no"], "|", r["voucher_type"], "|qty=", r["qty"])