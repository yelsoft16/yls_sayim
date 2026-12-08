import frappe


def execute():
    # Kavanoz adlı tüm ürünler
    it = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled FROM `tabItem`
           WHERE item_name LIKE '%%KAVANOZ%%' ORDER BY name""", as_dict=True)
    print("KAVANOZ_ITEM|", [(r["name"], r["item_name"]) for r in it])

    for kod in ["MMK 0019", "MMK 0020"]:
        dn = frappe.db.sql(
            """SELECT DATE_FORMAT(dn.posting_date,'%%Y-%%m') ay, dn.is_return, dn.docstatus,
                      SUM(dni.qty) qty, COUNT(*) c
               FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
               WHERE dni.item_code=%s AND dn.posting_date>='2026-05-01'
               GROUP BY ay, dn.is_return, dn.docstatus ORDER BY ay""", kod, as_dict=True)
        print(f"DN_{kod}|", dn)
        si = frappe.db.sql(
            """SELECT DATE_FORMAT(si.posting_date,'%%Y-%%m') ay, si.is_return, si.docstatus,
                      SUM(sii.qty) qty, COUNT(*) c
               FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
               WHERE sii.item_code=%s AND si.posting_date>='2026-05-01'
               GROUP BY ay, si.is_return, si.docstatus ORDER BY ay""", kod, as_dict=True)
        print(f"SI_{kod}|", si)
        bin_ = frappe.db.sql(
            "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s", kod, as_dict=True)
        print(f"BIN_{kod}|", bin_)
        # hiçbir dokümanda yok mu? tek toplam sorgusu
        cnt = frappe.db.sql(
            """SELECT 'DN' t, COUNT(*) c FROM `tabDelivery Note Item` WHERE item_code=%s
               UNION ALL SELECT 'SI', COUNT(*) FROM `tabSales Invoice Item` WHERE item_code=%s
               UNION ALL SELECT 'PR', COUNT(*) FROM `tabPurchase Receipt Item` WHERE item_code=%s
               UNION ALL SELECT 'PI', COUNT(*) FROM `tabPurchase Invoice Item` WHERE item_code=%s
               UNION ALL SELECT 'SE', COUNT(*) FROM `tabStock Entry Detail` WHERE item_code=%s
               UNION ALL SELECT 'SLE', COUNT(*) FROM `tabStock Ledger Entry` WHERE item_code=%s""",
            [kod]*6, as_dict=True)
        print(f"TUM_{kod}|", [(r["t"], r["c"]) for r in cnt if r["c"]])