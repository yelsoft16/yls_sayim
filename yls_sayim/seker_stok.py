import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT i.name AS item_code, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty), 0) AS stok,
               COALESCE(SUM(b.stock_value), 0) AS deger,
               MAX(b.valuation_rate) AS oran
        FROM `tabItem` i
        LEFT JOIN `tabBin` b ON b.item_code = i.name
        WHERE i.item_name LIKE '%ŞEKER%'
        GROUP BY i.name, i.item_name, i.item_group, i.stock_uom, i.disabled
        ORDER BY i.item_group, i.name
        """,
        as_dict=True,
    )
    print("## ADINDA 'ŞEKER' GEÇEN ÜRÜNLER VE STOK DURUMU")
    print("| Kod - Ad | Grup | Stok | Birim | Birim Değer | Stok Değeri | Pasif |")
    print("|---|---|---:|---|---:|---:|---|")
    for r in rows:
        print(f"| {r['item_code']} - {r['item_name']} | {r['item_group']} | {float(r['stok'] or 0):,.2f} | {r['stock_uom']} | {float(r['oran'] or 0):,.4f} | {float(r['deger'] or 0):,.2f} | {r['disabled']} |")

    # Depo bazlı detay (stok > 0 veya != 0)
    detay = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty, b.stock_uom, b.valuation_rate, b.stock_value
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE i.item_name LIKE '%ŞEKER%' AND b.actual_qty != 0
        ORDER BY b.actual_qty DESC
        """,
        as_dict=True,
    )
    print(f"\n## DEPO BAZLI (sıfırdan farklı) KAYITLAR: {len(detay)}")
    print("| Kod - Ad | Depo | Miktar | Birim Değer | Stok Değeri |")
    print("|---|---|---:|---:|---:|")
    for r in detay:
        print(f"| {r['item_code']} - {r['item_name']} | {r['warehouse']} | {float(r['actual_qty']):,.2f} {r['stock_uom']} | {float(r['valuation_rate'] or 0):,.4f} | {float(r['stock_value'] or 0):,.2f} |")
    return {"kalem": len(rows), "detay": len(detay)}