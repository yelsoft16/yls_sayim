import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, disabled
        FROM `tabItem`
        WHERE item_group = 'AMBALAJ' AND (item_name LIKE '%KOLİ%' OR item_name LIKE '%KOLI%')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print(f"## AMBALAJ GRUBU 'KOLİ' KARTLARI: {len(items)}")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)
    if not codes:
        print("Kart yok")
        return
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount, pi.creation
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.creation DESC
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ONAYLI 'KOLİ' FATURA SATIRLARI: {len(rows)}")
    print("| Tarih | Fatura | Tedarikçi | Kod - Ad | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | {float(r['base_rate'] or 0):,.4f} | {float(r['base_net_amount'] or 0):,.2f} |")
    # Ürün bazında özet
    print("\n## ÜRÜN BAZINDA ÖZET")
    print("| Kod - Ad | Fatura Sayısı | Toplam Miktar | Son Tarih |")
    print("|---|---:|---:|---|")
    agg = {}
    for r in rows:
        a = agg.setdefault((r["item_code"], r["item_name"]), {"n": 0, "qty": 0.0, "son": r["posting_date"]})
        a["n"] += 1
        a["qty"] += float(r["stock_qty"] or 0)
        a["son"] = max(str(a["son"]), str(r["posting_date"]))
    for (code, name), a in sorted(agg.items()):
        print(f"| {code} - {name} | {a['n']} | {a['qty']:,.2f} | {a['son']} |")
    return {"kart": len(items), "fatura_satir": len(rows)}