import frappe


def num(v):
    return float(v or 0)


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ARMUT KONS%' AND item_name LIKE '%TENEKE%'
           OR name IN ('AMB 0012', 'AMB 00012')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## ÜRÜN KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)
    if not codes:
        print("Kart bulunamadı")
        return
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total,
               pi.creation
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.creation DESC
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ONAYLI ALIŞ FATURALARI: {len(rows)}")
    print("| Tarih | Fatura | Tedarikçi | Kod - Ad | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    if rows:
        last = rows[0]
        print("\n## EN SON FATURA DETAYI")
        print(f"- Tarih: {last['posting_date']}")
        print(f"- Fatura: {last['fatura']} | Tedarikçi: {last['supplier_name']} | bill_no: {last['bill_no'] or '-'}")
        print(f"- Satır: {last['item_code']} - {last['item_name']} | {num(last['stock_qty']):,.2f} {last['stock_uom']}")
        print(f"- KDV hariç birim fiyat: {num(last['base_rate']):,.4f} | satır toplamı: {num(last['base_net_amount']):,.2f}")
        print(f"- Fatura net: {num(last['base_net_total']):,.2f} | KDV: {num(last['base_total_taxes_and_charges']):,.2f} | KDV dahil: {num(last['base_grand_total']):,.2f} | Durum: {last['status']}")
    return {"fatura": len(rows)}