import frappe


def execute():
    # Biber mamul kartları
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%BİBER%' AND (item_name LIKE '%KONSERVE%' OR item_name LIKE '%ŞERİT%' OR item_name LIKE '%KÜP%')
           OR name LIKE 'MMB%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## BİBER MAMUL KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)

    # En erken üretim fişi
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order, se.creation,
               sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code IN %(codes)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## BİBER ÜRETİM FİŞLERİ: {len(rows)} (tarihe göre)")
    if rows:
        print("\nİLK 15 (en eski):")
        print("| Tarih | Fiş | İş Emri | Ürün | Miktar |")
        print("|---|---|---|---|---:|")
        for r in rows[:15]:
            print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['item_code']} - {r['item_name']} | {float(r['transfer_qty'] or 0):,.2f} {r['stock_uom']} |")
        print("\nSON 5 (en yeni):")
        for r in rows[-5:]:
            print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['item_code']} | {float(r['transfer_qty'] or 0):,.2f} {r['stock_uom']} |")
        print(f"\nİLK ÜRETİM TARİHİ: {rows[0]['posting_date']} | Fiş: {rows[0]['stok_fisi']} | Ürün: {rows[0]['item_code']} - {rows[0]['item_name']} | {float(rows[0]['transfer_qty'] or 0):,.2f} {rows[0]['stock_uom']}")
    return {"ilk": rows[0]['posting_date'] if rows else None, "adet": len(rows)}