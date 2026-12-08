import frappe


def execute():
    # AMB 0017 (KARTON TAVA 5/1 KSM) benzeri tüm kartlar ve alım geçmişleri
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE (name LIKE 'AMB%17%' OR name LIKE 'AMB 0017%')
           OR item_name LIKE '%KARTON TAVA%'
           OR item_name LIKE '%TAVA%KSM%'
           OR item_name LIKE '%5/1 KSM%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## BENZER ÜRÜN KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")

    codes = tuple(it.name for it in items)
    if not codes:
        print("Benzer kart yok.")
        return

    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no,
            pii.item_code, pii.item_name,
            pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount,
            pi.base_grand_total, pi.status
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.name DESC
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## BENZER KARTLARIN ONAYLI ALIŞ FATURALARI: {len(rows)} satır")
    print("| Tarih | Fatura | Tedarikçi | Ürün | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name'] or '-'} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | {float(r['base_rate'] or 0):,.2f} | {float(r['base_net_amount'] or 0):,.2f} |")
    return {"kart": len(items), "satir": len(rows)}