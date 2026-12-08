import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%KAPAK%' AND item_name LIKE '%TENEKE%')
           OR name IN ('AMB 00075', 'AMB 0075', 'AMB 0113', 'AMB 0146', 'AMB 149')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## 'TENEKE KAPAK' KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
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
    print(f"\n## ONAYLI 'TENEKE KAPAK' FATURA SATIRLARI: {len(rows)}")
    print("| Tarih | Fatura | Tedarikçi | Kod - Ad | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    for r in rows:
        if r["docstatus"] != 1:
            continue
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | {float(r['base_rate'] or 0):,.4f} | {float(r['base_net_amount'] or 0):,.2f} |")
    # Ürün bazında özet
    print("\n## ÜRÜN BAZINDA ÖZET (onaylı)")
    print("| Kod - Ad | Fatura Sayısı | Toplam Miktar | Son Tarih |")
    agg = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        a = agg.setdefault((r["item_code"], r["item_name"]), {"n": 0, "qty": 0.0, "son": str(r["posting_date"])})
        a["n"] += 1
        a["qty"] += float(r["stock_qty"] or 0)
        a["son"] = max(a["son"], str(r["posting_date"]))
    for (code, name), a in sorted(agg.items()):
        print(f"| {code} - {name} | {a['n']} | {a['qty']:,.2f} | {a['son']} |")
    return {"kart": len(items), "fatura_satir": len([r for r in rows if r['docstatus'] == 1])}