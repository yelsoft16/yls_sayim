import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE name LIKE 'MMB%' AND (item_name LIKE '%10%' OR item_name LIKE '%10 /1%' OR item_name LIKE '%10/1%')
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## 10/1 BİBER MAMUL KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items) or ("__yok__",)
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order, se.docstatus, se.creation,
               sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture' AND sed.item_code IN %(codes)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date ASC, se.creation ASC, se.name ASC
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ÜRETİM FİŞLERİ (tüm docstatus): {len(rows)}")
    print("| # | Tarih | Stok Fişi | İş Emri | Durum | Ürün | Miktar (ADET) | Hedef Depo |")
    print("|---:|---|---|---|---|---|---:|---|")
    tot = 0.0
    for n, r in enumerate(rows, 1):
        ds = {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(r["docstatus"], str(r["docstatus"]))
        print(f"| {n} | {r['posting_date']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {ds} | {r['item_code']} - {r['item_name']} | {float(r['transfer_qty'] or 0):,.2f} | {r['t_warehouse']} |")
        if r["docstatus"] == 1:
            tot += float(r["transfer_qty"] or 0)
    print(f"\nONAYLI (docstatus=1) TOPLAM: {tot:,.2f} ADET")
    print("\n## GÜNLÜK TOPLAMLAR (onaylı)")
    gun = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        gun[str(r["posting_date"])] = gun.get(str(r["posting_date"]), 0.0) + float(r["transfer_qty"] or 0)
    for t, q in sorted(gun.items()):
        print(f"| {t} | {q:,.2f} |")
    if rows:
        onayli = [r for r in rows if r["docstatus"] == 1]
        print(f"\nİlk üretim: {onayli[0]['posting_date'] if onayli else '-'} | Son üretim: {onayli[-1]['posting_date'] if onayli else '-'}")
    return {"fis": len(rows), "toplam": tot}