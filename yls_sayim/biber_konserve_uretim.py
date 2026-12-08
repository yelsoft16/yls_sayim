import frappe


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem` WHERE name LIKE 'MMB%' OR (item_name LIKE '%BİBER%' AND item_name LIKE '%5/1%')
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## BİBER MAMUL KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)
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
    print(f"\n## ÜRETİM FİŞLERİ (tüm docstatus dahil): {len(rows)}")
    print("| Tarih | Fiş | İş Emri | docstatus | Ürün | Miktar | Hedef Depo |")
    print("|---|---|---|---|---|---:|---|")
    onayli = 0
    for r in rows:
        ds = {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(r["docstatus"], str(r["docstatus"]))
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {ds} | {r['item_code']} - {r['item_name']} | {float(r['transfer_qty'] or 0):,.2f} {r['stock_uom']} | {r['t_warehouse']} |")
        if r["docstatus"] == 1:
            onayli += 1
    # Ürün bazında onaylı toplam
    print("\n## ONAYLI (SUBMITTED) TOPLAMLAR — ÜRÜN BAZINDA")
    ozet = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        k = (r["item_code"], r["item_name"], r["stock_uom"])
        a = ozet.setdefault(k, {"qty": 0.0, "ilk": str(r["posting_date"]), "son": str(r["posting_date"]), "fis": set()})
        a["qty"] += float(r["transfer_qty"] or 0)
        a["ilk"] = min(a["ilk"], str(r["posting_date"]))
        a["son"] = max(a["son"], str(r["posting_date"]))
        a["fis"].add(r["stok_fisi"])
    for (code, name, uom), a in ozet.items():
        print(f"| {code} - {name} | {a['qty']:,.2f} {uom} | {len(a['fis'])} fiş | {a['ilk']} → {a['son']} |")
    # Günlük toplam
    print("\n## GÜNLÜK ÜRETİM TOPLAMLARI (onaylı)")
    gun = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        gun.setdefault((str(r["posting_date"]), r["item_code"]), 0.0)
        gun[(str(r["posting_date"]), r["item_code"])] += float(r["transfer_qty"] or 0)
    for (t, c), q in sorted(gun.items()):
        print(f"| {t} | {c} | {q:,.2f} |")
    print(f"\nToplam onaylı fiş: {onayli}")
    return {"fiş": len(rows)}