import frappe


def execute():
    print("## 1) NEGATİF STOK BAKİYESİ (fiilen kritik)")
    neg = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty, b.stock_uom,
               b.projected_qty, b.stock_value
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty < 0
        ORDER BY b.actual_qty ASC
        """,
        as_dict=True,
    )
    print("| Ürün Kodu - Ürün Adı | Grup | Depo | Mevcut Stok | Projeksiyon | Stok Değeri |")
    print("|---|---|---|---:|---:|---:|")
    for r in neg:
        print(f"| {r['item_code']} - {r['item_name']} | {r['item_group']} | {r['warehouse']} | {float(r['actual_qty']):,.2f} {r['stock_uom']} | {float(r['projected_qty'] or 0):,.2f} | {float(r['stock_value'] or 0):,.2f} |")

    print("\n## 2) NEGATİF PROJEKSİYON (rezerve/planlanan ihtiyaç stoğu aşıyor)")
    proj = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty, b.stock_uom,
               b.reserved_qty, b.reserved_qty_for_production, b.ordered_qty, b.projected_qty
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.projected_qty < 0 AND b.actual_qty >= 0
        ORDER BY b.projected_qty ASC
        LIMIT 60
        """,
        as_dict=True,
    )
    print("| Ürün Kodu - Ürün Adı | Grup | Depo | Mevcut | Rezerve | Üretim Rezerve | Sipariş | Projeksiyon |")
    print("|---|---|---|---:|---:|---:|---:|---:|")
    for r in proj:
        print(f"| {r['item_code']} - {r['item_name']} | {r['item_group']} | {r['warehouse']} | {float(r['actual_qty']):,.2f} {r['stock_uom']} | {float(r['reserved_qty'] or 0):,.2f} | {float(r['reserved_qty_for_production'] or 0):,.2f} | {float(r['ordered_qty'] or 0):,.2f} | {float(r['projected_qty']):,.2f} |")

    print(f"\nÖZET: negatif bakiye={len(neg)} kayıt | negatif projeksiyon={len(proj)} kayıt | reorder level tanımı=0")
    return {"negatif": len(neg), "projeksiyon": len(proj)}