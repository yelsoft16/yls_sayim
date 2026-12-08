import frappe


def execute():
    # Aday ürünler: elma dolgu premium + parçacıklı
    adaylar = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled, stock_uom
           FROM `tabItem`
           WHERE (item_name LIKE '%%DOLGU%%PREM%%ELMA%%' OR item_name LIKE '%%DOLGU%%PAR%%ELMA%%')
           ORDER BY name""",
        as_dict=True,
    )
    for a in adaylar:
        print("ADAY|", a["name"], "|", a["item_name"], "|", a["item_group"],
              "|disabled=", a["disabled"], "|uom=", a["stock_uom"])

    kodlar = [a["name"] for a in adaylar]
    if not kodlar:
        print("ADAY_YOK")
        return
    ph = ",".join(["%s"] * len(kodlar))

    # Sales Invoice aylık
    si = frappe.db.sql(
        f"""SELECT sii.item_code, DATE_FORMAT(si.posting_date, '%%Y-%%m') ay, si.is_return,
                   SUM(sii.qty) qty, SUM(sii.base_net_amount) tutar, COUNT(DISTINCT si.name) evrak
            FROM `tabSales Invoice Item` sii
            JOIN `tabSales Invoice` si ON si.name = sii.parent
            WHERE si.docstatus = 1 AND sii.item_code IN ({ph})
            GROUP BY sii.item_code, ay, si.is_return
            ORDER BY ay, sii.item_code""",
        kodlar, as_dict=True,
    )
    print("SI_SATIR|", len(si))
    for r in si:
        print("SI|", r["item_code"], "|", r["ay"], "|return=", r["is_return"],
              "|qty=", r["qty"], "|tutar=", r["tutar"], "|evrak=", r["evrak"])

    aralik = frappe.db.sql(
        f"""SELECT MIN(si.posting_date) mn, MAX(si.posting_date) mx
            FROM `tabSales Invoice` si
            JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
            WHERE si.docstatus = 1 AND sii.item_code IN ({ph})""",
        kodlar, as_dict=True,
    )
    print("SI_ARALIK|", aralik)

    # Delivery Note aylık (karşılaştırma)
    dn = frappe.db.sql(
        f"""SELECT dni.item_code, DATE_FORMAT(dn.posting_date, '%%Y-%%m') ay, dn.is_return,
                   SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak
            FROM `tabDelivery Note Item` dni
            JOIN `tabDelivery Note` dn ON dn.name = dni.parent
            WHERE dn.docstatus = 1 AND dni.item_code IN ({ph})
            GROUP BY dni.item_code, ay, dn.is_return
            ORDER BY ay, dni.item_code""",
        kodlar, as_dict=True,
    )
    print("DN_SATIR|", len(dn))
    for r in dn:
        print("DN|", r["item_code"], "|", r["ay"], "|return=", r["is_return"],
              "|qty=", r["qty"], "|evrak=", r["evrak"])