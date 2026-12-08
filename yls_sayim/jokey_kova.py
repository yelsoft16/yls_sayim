import frappe


def execute():
    print("### TEDARİKÇİ JOKEY")
    for r in frappe.db.sql(
        "SELECT name, supplier_name, disabled FROM `tabSupplier` WHERE name LIKE '%%JOKEY%%' OR supplier_name LIKE '%%JOKEY%%'", as_dict=True):
        print("|", r["name"], "|", r["supplier_name"], "| pasif:", r["disabled"])

    print()
    print("### 6 KG KOVA ADAYLARI (AMBALAJ)")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
          AND (LOWER(item_name) LIKE '%%kova%%' OR LOWER(item_name) LIKE '%%6 kg%%' OR LOWER(item_name) LIKE '%%6kg%%')
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### JOKEY'DEN ALIMLAR (onaylı PI, kova içeren)")
    for r in frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier, pi.supplier_name, pii.item_code, pii.item_name,
               pii.qty, pii.uom, pii.conversion_factor, pii.stock_qty, pii.stock_uom,
               pii.rate, pii.net_rate, pii.stock_uom_rate, pii.base_net_rate
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1
          AND (pi.supplier LIKE '%%JOKEY%%' OR pi.supplier_name LIKE '%%JOKEY%%')
          AND (LOWER(pii.item_name) LIKE '%%kova%%' OR LOWER(pii.item_name) LIKE '%%6 kg%%' OR LOWER(pii.item_name) LIKE '%%6kg%%')
        ORDER BY pi.posting_date DESC, pi.name DESC
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["supplier_name"], "|", r["item_code"], "|", (r["item_name"] or "")[:40],
              "| qty:", r["qty"], r["uom"], "| cf:", r["conversion_factor"], "| rate:", r["rate"], "| net:", r["net_rate"], "| stock_uom_rate:", r["stock_uom_rate"], "| base_net:", r["base_net_rate"])

    print()
    print("### JOKEY TÜM PI SATIRLARI (son 30)")
    for r in frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.rate, pii.stock_uom_rate
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND (pi.supplier LIKE '%%JOKEY%%' OR pi.supplier_name LIKE '%%JOKEY%%')
        ORDER BY pi.posting_date DESC, pi.name DESC LIMIT 30
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["item_code"], "|", (r["item_name"] or "")[:42], "|", r["qty"], r["uom"], "| rate:", r["rate"], "| st:", r["stock_uom_rate"])
    return {}