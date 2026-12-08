import frappe


def num(v):
    return float(v or 0)


def execute():
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%TENEKE%' AND (item_name LIKE '%10 KG%' OR item_name LIKE '%10/1%' OR item_name LIKE '%10 KG%' OR item_name LIKE '%10/1%'))
           OR name IN ('AMB 0151', 'AMB 0152', 'AMB 00051', 'AMB 0051', 'AMB 00151')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## 10 KG TENEKE KARTLARI")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    codes = tuple(k["name"] for k in kart) or ("__yok__",)

    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(codes)s
        ORDER BY pi.posting_date, pi.name
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## FATURA SATIRLARI: {len(rows)}")
    print("| Tarih | Fatura | docstatus | Tedarikçi | Kalem | Miktar | Birim Fiyat (net) | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    if rows:
        son = [r for r in rows if r["docstatus"] == 1]
        if son:
            s = son[-1]
            print(f"\n## EN SON ONAYLI: {s['fatura']} | {s['posting_date']} | {s['supplier_name']} | {num(s['stock_qty']):,.2f} {s['stock_uom']} | birim fiyat: {num(s['base_rate']):,.4f} | tutar: {num(s['base_net_amount']):,.2f}")
            print(f"Fatura net: {num(s['base_net_total']):,.2f} | KDV: {num(s['base_total_taxes_and_charges']):,.2f} | dahil: {num(s['base_grand_total']):,.2f}")
    # İrsaliye kontrolü
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.supplier_name, pri.item_code, pri.item_name, pri.stock_qty
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND pri.item_code IN %(codes)s
        ORDER BY pr.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ALIŞ İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} |")
    return {"fatura": len(rows), "kart": len(kart)}