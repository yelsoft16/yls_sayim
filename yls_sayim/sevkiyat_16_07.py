import frappe


def execute():
    tarih = "2026-07-16"
    print(f"=== {tarih} tarihli iş emrinden üretilen mamuller ===\n")
    print("Not: Sadece 'Manufacture' tipi Stock Entry, work_order bağlantılı, docstatus=1, pozitif giriş\n")

    rows = frappe.db.sql("""
        SELECT
            ste.name AS fis,
            ste.posting_date,
            ste.creation,
            ste.work_order,
            wo.production_item,
            wo.qty AS wo_qty,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.t_warehouse
        FROM `tabStock Entry` ste
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = ste.name
        INNER JOIN `tabWork Order` wo ON wo.name = ste.work_order
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date = %s
          AND sed.t_warehouse IS NOT NULL
        ORDER BY ste.creation ASC, sed.idx ASC
    """, (tarih,), as_dict=True)

    if not rows:
        print("Bu tarihte Manufacture fişi ile üretim bulunamadı.")
        return

    print(f"Toplam üretim satırı: {len(rows)}\n")
    print(f"{'Saat':<6} {'Stok Fişi':<22} {'İş Emri':<22} {'Ürün Kodu':<12} {'Ürün Adı':<35} {'WO Plan':>8} {'Üretilen':>9} {'Depo'}")
    print("-" * 145)

    toplam_uretim = 0
    grp = {}
    for r in rows:
        saat = str(r.creation.time())[:5] if r.creation else "?"
        wh = (r.t_warehouse or '').replace(' - FURISAN', '')
        ad = (r.item_name or '')[:34]
        print(f"{saat:<6} {r.fis:<22} {r.work_order:<22} {r.item_code:<12} {ad:<35} {r.wo_qty or 0:>8.0f} {r.qty:>9.0f} {wh}")
        toplam_uretim += r.qty
        key = (r.item_code, r.item_name)
        grp[key] = grp.get(key, 0) + r.qty

    print("-" * 145)
    print(f"TOPLAM: {toplam_uretim:,.0f} adet")

    print("\n=== Ürün Bazında Özet ===\n")
    for (kod, ad), toplam in sorted(grp.items(), key=lambda x: -x[1]):
        print(f"  {kod:<14} {ad[:40]:<40} {toplam:>9.0f}")
