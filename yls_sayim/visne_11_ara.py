import frappe


def execute():
    print("### VİŞNE İÇEREN ÜRÜNLER (tüm gruplar)")
    rows = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty),0) q, COALESCE(SUM(b.stock_value),0) v
        FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
        WHERE i.item_name LIKE '%VİŞNE%' OR i.item_name LIKE '%VIŞNE%' OR i.item_name LIKE '%vişne%'
           OR i.item_name LIKE '%VISNE%' OR i.item_name LIKE '%Visne%'
        GROUP BY i.name ORDER BY i.item_group, i.name
        """, as_dict=True)
    for r in rows:
        print("|", r["name"], "|", (r["item_name"] or "")[:62], "|", r["item_group"], "|", r["stock_uom"],
              "| q:", r["q"], "| v:", f"{float(r['v'] or 0):,.2f}", "| pasif:", r["disabled"])

    print()
    print("### '1/1' GEÇEN ÜRÜNLER")
    rows2 = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty),0) q
        FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
        WHERE i.item_name LIKE '%1/1%'
        GROUP BY i.name ORDER BY i.item_group, i.name
        """, as_dict=True)
    for r in rows2:
        print("|", r["name"], "|", (r["item_name"] or "")[:72], "|", r["item_group"], "| q:", r["q"], "| pasif:", r["disabled"])

    print()
    print("### MMV / MMK KODLU ÜRÜNLER (vişne şüphesi için tam liste)")
    rows3 = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty),0) q
        FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
        WHERE i.name LIKE 'MMV%' OR i.name LIKE 'MMK%' OR i.name LIKE 'MMÇ%'
        GROUP BY i.name ORDER BY i.name
        """, as_dict=True)
    for r in rows3:
        print("|", r["name"], "|", (r["item_name"] or "")[:72], "|", r["item_group"], "| q:", r["q"], "| pasif:", r["disabled"])
    return {}