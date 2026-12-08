import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE name IN ('AMB 0074', 'AMB 00074', 'AMB 074', 'AMB 74')
           OR item_name LIKE '%BİBER KOLİSİ%' OR item_name LIKE '%BİBER%KOLİ%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## BENZER KARTLAR")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)

    rows = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC
        """,
        {"codes": codes},
        as_dict=True,
    ) if codes else []
    print(f"\n## BU KARTLARIN FATURA SATIRLARI: {len(rows)}")
    for r in rows:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    for etiket, like in [("BİBER", "%BİBER%"), ("BİBER KOLİ", "%BİBER%KOLİ%")]:
        like_rows = frappe.db.sql(
            """
            SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
                   pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pii.item_name LIKE %(l)s
            ORDER BY pi.posting_date DESC
            """,
            {"l": like},
            as_dict=True,
        )
        print(f"\n## ADINDA '{etiket}' GEÇEN: {len(like_rows)}")
        for r in like_rows[:15]:
            print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")
    return {"kart": len(items), "fatura": len(rows)}