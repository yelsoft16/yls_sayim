import frappe


def execute():
    # Adında ARMUT KONS geçen tüm kartlar
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ARMUT%' AND (item_name LIKE '%TENEKE%' OR item_name LIKE '%KUTU%')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## ADINDA ARMUT + TENEKE/KUTU GEÇEN KARTLAR")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items) if items else ()

    # Fatura satırlarında (kod bağımsız) ARMUT KONS teneke
    like = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%ARMUT KONS%' AND pii.item_name LIKE '%TENEKE%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## FATURA SATIR ADI 'ARMUT KONS' + 'TENEKE': {len(like)}")
    for r in like:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    # Kod varyantlarıyla PI
    var = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE REPLACE(pii.item_code,' ','') IN ('AMB0012','AMB00012','AMB012','AMB12')
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## KOD VARYANTLARI PI: {len(var)}")
    for r in var:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} |")

    # İrsaliyeler (fatura bekleyen?)
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_name LIKE '%ARMUT KONS%' AND pri.item_name LIKE '%TENEKE%'
        ORDER BY pr.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## İRSALİYE 'ARMUT KONS': {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} |")
    return {"kart": len(items), "fatura_like": len(like), "irsaliye": len(pr)}