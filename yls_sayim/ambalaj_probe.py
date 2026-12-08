import frappe


def execute():
    print("### ITEM GROUP AĞACI — AMBALAJ")
    for r in frappe.db.sql(
        "SELECT name, parent_item_group, is_group, lft, rgt FROM `tabItem Group` WHERE name LIKE '%%AMBALAJ%%' OR parent_item_group LIKE '%%AMBALAJ%%' ORDER BY lft",
        as_dict=True):
        print("|", r["name"], "| üst:", r["parent_item_group"], "| grup:", r["is_group"], "| lft:", r["lft"], "| rgt:", r["rgt"])

    print()
    print("### AMBALAJ GRUBUNDAKİ ÜRÜNLER (alt gruplar dahil)")
    rows = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled, i.is_stock_item,
               i.last_purchase_rate, IFNULL(SUM(b.actual_qty),0) qty, IFNULL(SUM(b.stock_value),0) sv
        FROM `tabItem` i
        LEFT JOIN `tabBin` b ON b.item_code = i.name
        WHERE i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
        GROUP BY i.name, i.item_name, i.item_group, i.stock_uom, i.disabled, i.is_stock_item, i.last_purchase_rate
        ORDER BY i.name
        """, as_dict=True)
    print("| KAYIT |", len(rows))
    nz = 0
    zero = 0
    tot = 0.0
    neg = 0
    nolpr = 0
    for r in rows:
        q = float(r["qty"] or 0)
        v = float(r["sv"] or 0)
        if q != 0:
            nz += 1
            tot += v
        else:
            zero += 1
        if q < 0:
            neg += 1
        if not r["last_purchase_rate"]:
            nolpr += 1
    print("| STOKLU |", nz, "| STOKSUZ |", zero, "| NEGATİF |", neg, "| TOPLAM DEĞER |", f"{tot:,.2f}", "| SON ALIM FİYATI 0 OLAN |", nolpr)

    print()
    print("### ALT GRUP VAR MI?")
    r = frappe.db.sql("SELECT COUNT(*) n FROM `tabItem Group` WHERE parent_item_group='AMBALAJ'", as_dict=True)[0]
    print("| AMBALAJ alt grup sayısı:", r["n"])

    print()
    print("### SON ALIM FİYATI KONTROLÜ (örnek 10: item.last_purchase_rate vs son PI)")
    for r in frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.last_purchase_rate,
               (SELECT pii.rate FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
                WHERE pii.item_code=i.name AND pi.docstatus=1 ORDER BY pi.posting_date DESC, pi.name DESC LIMIT 1) son_pi_rate,
               (SELECT pi.posting_date FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
                WHERE pii.item_code=i.name AND pi.docstatus=1 ORDER BY pi.posting_date DESC, pi.name DESC LIMIT 1) son_pi_tarih
        FROM `tabItem` i
        WHERE i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
        ORDER BY i.name LIMIT 12
        """, as_dict=True):
        print("|", r["name"], "|", (r["item_name"] or "")[:32], "| last_pr:", r["last_purchase_rate"], "| son PI:", r["son_pi_rate"], "|", r["son_pi_tarih"])

    print()
    print("### NEGATİF STOKLU AMBALAJLAR")
    for r in frappe.db.sql(
        """
        SELECT b.item_code, b.warehouse, b.actual_qty, b.stock_value, b.valuation_rate
        FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        WHERE i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
          AND b.actual_qty < 0 ORDER BY b.item_code
        """, as_dict=True):
        print("|", r["item_code"], "|", r["warehouse"][:24], "| qty:", r["actual_qty"], "| value:", r["stock_value"], "| rate:", r["valuation_rate"])
    return {}