import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Ürün kartları
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, disabled, is_stock_item, valuation_method
        FROM `tabItem`
        WHERE name IN ('MMV 0001', 'MMV 0001-1') OR item_name LIKE '%VİŞNE KONSERVESİ%5/1%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## ÜRÜN KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | pasif={it.disabled} | değerleme={it.valuation_method or '-'} |")

    codes = [it.name for it in items]
    if not codes:
        print("Kart bulunamadı")
        return

    # 2) Son üretim fişleri çıktı satırları (birim maliyet = basic_valuation_rate)
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order,
               sed.item_code, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.valuation_rate, sed.basic_amount
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code IN %(codes)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date DESC, se.name DESC
        LIMIT 15
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    print(f"\n## SON ÜRETİM FİŞLERİ (çıktı satırı birim maliyeti)")
    print("| Tarih | Stok Fişi | Ürün | Miktar | Birim Maliyet (basic_valuation_rate) | Çıktı Değeri |")
    print("|---|---|---|---|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['item_code']} | {float(r['transfer_qty'] or 0):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} |")

    # 3) Güncel stok (Bin)
    bins = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value
        FROM `tabBin`
        WHERE item_code IN %(codes)s AND actual_qty != 0
        ORDER BY item_code, warehouse
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    print("\n## GÜNCEL STOK (Bin)")
    print("| Ürün | Depo | Miktar | Birim Değer (valuation_rate) | Stok Değeri |")
    print("|---|---|---|---:|---:|")
    for r in bins:
        print(f"| {r['item_code']} | {r['warehouse']} | {num(r['actual_qty']):,.2f} | {num(r['valuation_rate']):,.4f} | {num(r['stock_value']):,.2f} |")

    # 4) Son üretim fişinin girdi detayı (maliyet bileşenleri)
    if rows:
        last_doc = rows[0]["stok_fisi"]
        ins = frappe.db.sql(
            """
            SELECT sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom,
                   sed.basic_rate, sed.basic_amount, sed.s_warehouse
            FROM `tabStock Entry Detail` sed
            WHERE sed.parent = %(doc)s AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
            ORDER BY sed.idx
            """,
            {"doc": last_doc},
            as_dict=True,
        )
        print(f"\n## SON ÜRETİM FİŞİ GİRDİLERİ ({last_doc}, {rows[0]['posting_date']})")
        tot = 0.0
        print("| Girdi | Miktar | Birim | Birim Değer | Tutar |")
        print("|---|---|---|---:|---:|")
        for g in ins:
            tot += num(g["basic_amount"])
            print(f"| {g['item_code']} - {g['item_name']} | {num(g['transfer_qty']):,.2f} | {g['stock_uom']} | {num(g['basic_rate']):,.4f} | {num(g['basic_amount']):,.2f} |")
        out_qty = num(rows[0]["transfer_qty"])
        print(f"GİRDİ TOPLAM TUTAR: {tot:,.2f} | ÇIKTI: {out_qty:,.2f} ADET | HESAPLANAN BİRİM MALİYET: {tot/out_qty if out_qty else 0:,.4f}")
    return {"son_fis": rows[0]["stok_fisi"] if rows else None}