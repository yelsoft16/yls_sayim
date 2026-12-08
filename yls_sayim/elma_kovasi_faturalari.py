import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ELMA KOVA%15/1%' OR item_name LIKE '%PLASTİK KOVA 15/1%'
           OR name IN ('AMB 0087', 'AMB 00087')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## BENZER ÜRÜN KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)

    rows = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.status
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.creation DESC
        """,
        {"codes": codes},
        as_dict=True,
    ) if codes else []
    print(f"\n## FATURA SATIRLARI: {len(rows)}")
    for r in rows:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.4f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    # Kod/ad varyantlı fatura taraması: 'BASKILI PLASTIK ELMA KOVA'
    like = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%BASKILI%KOVA%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## ADINDA 'BASKILI KOVA' GEÇEN FATURA SATIRLARI: {len(like)}")
    for r in like:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")
    return {"kart": len(items), "fatura": len(rows), "like": len(like)}