import frappe


def execute():
    kartlar = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty), 0) stok,
               COALESCE(SUM(b.stock_value), 0) deger
        FROM `tabItem` i
        LEFT JOIN `tabBin` b ON b.item_code = i.name
        WHERE i.item_name LIKE '%ELMA%' AND i.item_group = 'HAMMADDE'
        GROUP BY i.name, i.item_name, i.item_group, i.stock_uom, i.disabled
        ORDER BY i.name
        """,
        as_dict=True,
    )
    print(f"## HAMMADDE GRUBUNDA 'ELMA' GEÇEN KARTLAR: {len(kartlar)}")
    print("| Kod - Ad | Grup | Birim | Stok | Stok Değeri | Pasif |")
    print("|---|---|---|---:|---:|---|")
    tot = {}
    for k in kartlar:
        print(f"| {k['name']} - {k['item_name']} | {k['item_group']} | {k['stock_uom']} | {float(k['stok'] or 0):,.2f} | {float(k['deger'] or 0):,.2f} | {k['disabled']} |")
        if float(k["stok"] or 0) != 0:
            tot[k["stock_uom"]] = tot.get(k["stock_uom"], 0.0) + float(k["stok"] or 0)
    print("\n## SIFIRDAN FARKLI TOPLAMLAR")
    for uom, q in tot.items():
        print(f"| {uom} | {q:,.2f} |")

    print("\n## DEPO BAZLI DETAY (sıfırdan farklı)")
    det = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty, b.stock_uom, b.valuation_rate, b.stock_value
        FROM `tabBin` b INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE i.item_name LIKE '%ELMA%' AND i.item_group = 'HAMMADDE' AND b.actual_qty != 0
        ORDER BY b.actual_qty DESC
        """,
        as_dict=True,
    )
    print("| Kod - Ad | Depo | Miktar | Birim Değer | Değer |")
    print("|---|---|---:|---:|---:|")
    for d in det:
        print(f"| {d['item_code']} - {d['item_name']} | {d['warehouse']} | {float(d['actual_qty']):,.2f} {d['stock_uom']} | {float(d['valuation_rate'] or 0):,.4f} | {float(d['stock_value'] or 0):,.2f} |")
    if not det:
        print("(sıfırdan farklı kayıt yok)")

    # Tüm gruplarda elma (bilgi)
    print("\n## BİLGİ: DİĞER GRUPLARDA 'ELMA' (stok != 0)")
    diger = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty, b.stock_uom
        FROM `tabBin` b INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE i.item_name LIKE '%ELMA%' AND i.item_group != 'HAMMADDE' AND b.actual_qty > 0
        ORDER BY i.item_group, b.actual_qty DESC LIMIT 25
        """,
        as_dict=True,
    )
    for d in diger:
        print(f"| {d['item_code']} - {d['item_name']} | {d['item_group']} | {d['warehouse']} | {float(d['actual_qty']):,.2f} {d['stock_uom']} |")
    return {"kart": len(kartlar)}