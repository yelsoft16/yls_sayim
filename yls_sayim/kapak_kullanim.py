import frappe


def execute():
    # Tüm 'kapak' içeren ürünler (grup dahil)
    items = frappe.db.sql(
        """SELECT name, item_name, item_group, disabled, has_batch_no, stock_uom,
                  creation, modified_by, modified
           FROM `tabItem`
           WHERE item_name LIKE '%kapak%' OR item_name LIKE '%KAPAK%'
           ORDER BY item_name, name""",
        as_dict=True,
    )
    print("KAPAK_URUN|", len(items))
    for r in items:
        print("ITEM|", r.name, "|", r.item_name, "|grup=", r.item_group, "|disabled=", r.disabled,
              "|batch=", r.has_batch_no, "|olusturma=", r.creation, "|degisen=", r.modified, "|", r.modified_by)

    # Her biri için kullanım: Bin (stok), SLE hareket, BOM, satınalma
    for r in items:
        it = r.name
        bin = frappe.db.sql(
            "SELECT IFNULL(SUM(actual_qty),0) q FROM `tabBin` WHERE item_code=%s", it
        )[0][0]
        sle = frappe.db.count("Stock Ledger Entry", {"item_code": it, "is_cancelled": 0})
        bom = frappe.db.count("BOM Item", {"item_code": it})
        dn = frappe.db.count("Delivery Note Item", {"item_code": it, "docstatus": 1})
        pr = frappe.db.count("Purchase Receipt Item", {"item_code": it, "docstatus": 1})
        ste = frappe.db.count("Stock Entry Detail", {"item_code": it, "docstatus": 1})
        print("KULLANIM|", it, "|bin=", bin, "|sle=", sle, "|bom=", bom, "|dn=", dn, "|pr=", pr, "|ste=", ste)