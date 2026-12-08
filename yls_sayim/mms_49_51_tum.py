import frappe


def execute():
    # Tüm MMŞ varyantları (0008 dahil) için qty 49/51 olan DN ve SI, her durumda
    items = [r["name"] for r in frappe.db.sql("SELECT name FROM `tabItem` WHERE name LIKE 'MMŞ%'", as_dict=True)]
    print("ITEMS|", items)

    for it in items:
        dn = frappe.db.sql(
            """SELECT dni.parent dn, dni.qty, dn.posting_date, dn.customer_name, dn.docstatus, dn.is_return
               FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
               WHERE dni.item_code=%s AND dni.qty IN (49, 51)""",
            it,
            as_dict=True,
        )
        if dn:
            print("DN_49_51|", it, "|", dn)
        si = frappe.db.sql(
            """SELECT sii.parent si, sii.qty, sii.dn_detail, sii.delivery_note, si.posting_date,
                      si.customer_name, si.docstatus, si.is_return
               FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
               WHERE sii.item_code=%s AND sii.qty IN (49, 51)""",
            it,
            as_dict=True,
        )
        if si:
            print("SI_49_51|", it, "|", si)
    print("TARAMA_BITTI")