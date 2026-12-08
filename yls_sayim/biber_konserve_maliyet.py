import frappe


def num(v):
    return float(v or 0)


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, disabled
        FROM `tabItem` WHERE name IN ('MMB 0002', 'MMB 0006')
        """,
        as_dict=True,
    )
    print("## ÜRÜN KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items)

    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order,
               sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.basic_amount, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code IN %(codes)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.name
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## 5/1 BİBER ÜRETİM FİŞLERİ (onaylı): {len(rows)}")
    print("| Tarih | Fiş | İş Emri | Ürün | Miktar | Fişe İşlenen Birim Maliyet | Çıktı Değeri |")
    print("|---|---|---|---|---:|---:|---:|")
    tot_qty = tot_val = 0.0
    for r in rows:
        q = num(r["transfer_qty"])
        v = num(r["basic_amount"])
        ur = num(r["basic_rate"])
        tot_qty += q
        tot_val += v
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['item_code']} - {r['item_name']} | {q:,.2f} {r['stock_uom']} | {ur:,.4f} | {v:,.2f} |")
    if tot_qty:
        print(f"\nTOPLAM: {tot_qty:,.2f} ADET | Çıktı değeri: {tot_val:,.2f} TL | Ağırlıklı birim maliyet: {tot_val/tot_qty:,.4f} TL/ADET")

    # Her fiş için girdi değeri kontrolü
    print("\n## FİŞ BAZINDA GİRDİ/ÇIKTI DEĞER KONTROLÜ")
    print("| Tarih | Fiş | Girdi (s_warehouse) Değeri | Çıktı Değeri | Fark |")
    print("|---|---|---:|---:|---:|")
    for r in rows:
        ins = frappe.db.sql(
            """
            SELECT COALESCE(SUM(basic_amount), 0) g FROM `tabStock Entry Detail`
            WHERE parent = %s AND s_warehouse IS NOT NULL AND s_warehouse != ''
            """,
            r["stok_fisi"],
            as_dict=True,
        )
        g = num(ins[0]["g"])
        v = num(r["basic_amount"])
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {g:,.2f} | {v:,.2f} | {g-v:,.2f} |")

    # Son fişin girdi detayı
    son = rows[-1]
    print(f"\n## SON FİŞ GİRDİ DETAYI: {son['stok_fisi']} ({son['posting_date']})")
    girdiler = frappe.db.sql(
        """
        SELECT sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.basic_amount, sed.s_warehouse
        FROM `tabStock Entry Detail` sed
        WHERE sed.parent = %s AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        ORDER BY sed.idx
        """,
        son["stok_fisi"],
        as_dict=True,
    )
    print("| Girdi Ürünü | Miktar | Birim Fiyat | Değer | Depo | Kaynak |")
    print("|---|---|---:|---:|---|---|")
    toplam = 0.0
    for g in girdiler:
        toplam += num(g["basic_amount"])
        print(f"| {g['item_code']} - {g['item_name']} | {num(g['transfer_qty']):,.2f} {g['stock_uom']} | {num(g['basic_rate']):,.4f} | {num(g['basic_amount']):,.2f} | {g['s_warehouse']} |")
    print(f"GİRDİ TOPLAMI: {toplam:,.2f} TL")

    # Güncel stok değerlemesi
    print("\n## GÜNCEL STOK DEĞERLEMESİ (Bin)")
    b = frappe.db.sql(
        """
        SELECT b.item_code, i.item_name, b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value
        FROM `tabBin` b INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.item_code IN %(codes)s AND b.actual_qty != 0
        """,
        {"codes": codes},
        as_dict=True,
    )
    for x in b:
        print(f"| {x['item_code']} - {x['item_name']} | {x['warehouse']} | {float(x['actual_qty']):,.2f} | {float(x['valuation_rate'] or 0):,.4f} | {float(x['stock_value'] or 0):,.2f} |")
    if not b:
        print("(stokta kalan yok)")
    return {"fis": len(rows), "toplam_adet": round(tot_qty, 2)}