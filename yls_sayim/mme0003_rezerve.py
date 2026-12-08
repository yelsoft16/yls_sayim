import frappe


def execute():
    r = frappe.db.sql(
        """SELECT item_code, warehouse, actual_qty, reserved_qty, ordered_qty, projected_qty,
                  reserved_qty_for_production, reserved_qty_for_sub_contract, valuation_rate
           FROM `tabBin` WHERE item_code='MME 0003'""",
        as_dict=True,
    )
    for x in r:
        print("BIN|", x)
    # Rezervasyona konu evraklar
    so = frappe.db.sql(
        """SELECT so.name, so.customer_name, soi.qty, soi.delivered_qty, so.status, so.docstatus
           FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
           WHERE soi.item_code='MME 0003' AND so.docstatus=1 AND soi.qty > soi.delivered_qty""",
        as_dict=True,
    )
    print("ACIK_SO|", so)
    # Taslak sevk/stok fişleri
    taslak_dn = frappe.db.sql(
        """SELECT dni.parent, dni.qty FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code='MME 0003' AND dn.docstatus=0""",
        as_dict=True,
    )
    print("TASLAK_DN|", taslak_dn)
    taslak_ste = frappe.db.sql(
        """SELECT sed.parent, sed.qty FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` ste ON ste.name=sed.parent
           WHERE sed.item_code='MME 0003' AND ste.docstatus=0""",
        as_dict=True,
    )
    print("TASLAK_STE|", taslak_ste)