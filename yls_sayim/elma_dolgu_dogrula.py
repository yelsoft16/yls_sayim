import frappe


def execute():
    # 1) Alias kontrolü: elma premium/parçacıklı adı geçen tüm SI kodları
    kodlar = frappe.db.sql(
        """SELECT sii.item_code, sii.item_name, sii.uom, COUNT(*) c
           FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND sii.item_name LIKE '%%ELMA%%'
             AND (sii.item_name LIKE '%%PREM%%' OR sii.item_name LIKE '%%PARÇACIK%%')
           GROUP BY sii.item_code, sii.item_name, sii.uom ORDER BY sii.item_code""",
        as_dict=True)
    print("KODLAR|")
    for r in kodlar:
        print("  ", r["item_code"], "|", r["item_name"], "|", r["uom"], "|", r["c"])

    # 2) İade faturaları detayı
    ret = frappe.db.sql(
        """SELECT si.name, si.posting_date, si.return_against, sii.item_code, sii.qty,
                  sii.base_net_amount, sii.uom
           FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND si.is_return=1 AND sii.item_code IN ('MME 0013','MML 0006')
           ORDER BY si.posting_date""",
        as_dict=True)
    print("IADE|")
    for r in ret:
        print("  ", r["name"], "|", r["posting_date"], "|against=", r["return_against"], "|",
              r["item_code"], "|qty=", r["qty"], "|tutar=", r["base_net_amount"], "|", r["uom"])

    # 3) Genel toplam doğrulaması
    tot = frappe.db.sql(
        """SELECT sii.item_code,
                  SUM(CASE WHEN si.is_return=0 THEN sii.qty ELSE 0 END) brut_qty,
                  SUM(CASE WHEN si.is_return=1 THEN sii.qty ELSE 0 END) iade_qty,
                  SUM(CASE WHEN si.is_return=0 THEN sii.base_net_amount ELSE 0 END) brut_tutar,
                  SUM(CASE WHEN si.is_return=1 THEN sii.base_net_amount ELSE 0 END) iade_tutar
           FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND sii.item_code IN ('MME 0013','MML 0006')
           GROUP BY sii.item_code""",
        as_dict=True)
    print("TOT|")
    for r in tot:
        print("  ", r["item_code"], "|brut_qty=", r["brut_qty"], "|iade_qty=", r["iade_qty"],
              "|brut_tutar=", r["brut_tutar"], "|iade_tutar=", r["iade_tutar"])

    # 4) MMD 0005 (4kg parçacıklı) kontrolü
    m5 = frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND sii.item_code='MMD 0005'""", as_dict=True)
    print("MMD0005_SI|", m5)
    m5d = frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dn.docstatus=1 AND dni.item_code='MMD 0005'""", as_dict=True)
    print("MMD0005_DN|", m5d)

    # 5) UOM birim tutarlılığı (tüm satırlar ADET mi?)
    uom = frappe.db.sql(
        """SELECT sii.uom, COUNT(*) c FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE si.docstatus=1 AND sii.item_code IN ('MME 0013','MML 0006')
           GROUP BY sii.uom""", as_dict=True)
    print("UOM|", uom)