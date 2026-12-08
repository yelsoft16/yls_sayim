import frappe


def execute():
    print("=== YMV 0002 - 2. BOY VİŞNE | Yan Ürün Analizi ===\n")

    item = frappe.get_doc("Item", "YMV 0002")
    print(f"Ürün: {item.name} - {item.item_name} | {item.stock_uom}")
    print(f"Item Group: {item.item_group}\n")

    # 2026 stok hareketleri
    rows = frappe.db.sql("""
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no, sle.creation
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMV 0002'
          AND sle.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sle.is_cancelled = 0
        ORDER BY sle.posting_date ASC, sle.creation ASC
    """, as_dict=True)

    if not rows:
        print("2026 yılında hareket yok.")
        return

    print(f"=== Tüm 2026 Hareketler ({len(rows)} kayıt) ===\n")
    print(f"{'Tarih':<12} {'Saat':<6} {'Tip':<22} {'Fiş No':<24} {'Miktar':>10} {'Depo':<25} {'Batch'}")
    print("-" * 115)

    toplam_giris = 0
    toplam_cikis = 0
    for r in rows:
        saat = str(r.creation.time())[:5] if r.creation else "?"
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"{str(r.posting_date):<12} {saat:<6} {r.voucher_type:<22} {r.voucher_no:<24} {r.actual_qty:>10.2f} {wh:<25} {r.batch_no or 'YOK'}")
        if r.actual_qty > 0:
            toplam_giris += r.actual_qty
        else:
            toplam_cikis += r.actual_qty

    print("-" * 115)
    print(f"Toplam giriş: {toplam_giris:,.2f} | Toplam çıkış: {toplam_cikis:,.2f} | Net: {toplam_giris+toplam_cikis:,.2f}")

    # Sadece Manufacture (yan ürün olarak çıkan) hareketleri
    print(f"\n=== Manufacture (Yan Ürün Olarak Çıkan) Hareketleri ===\n")
    yan_urun_rows = frappe.db.sql("""
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Ledger Entry` sle
        INNER JOIN `tabStock Entry` ste ON ste.name = sle.voucher_no
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = ste.name AND sed.item_code = 'YMV 0002'
        WHERE sle.item_code = 'YMV 0002'
          AND ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND sle.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        ORDER BY sle.posting_date ASC
    """, as_dict=True)

    if yan_urun_rows:
        print(f"{'Tarih':<12} {'Fiş No':<24} {'Miktar':>10} {'s_warehouse':<25} {'t_warehouse':<25}")
        print("-" * 100)
        toplam_yan = 0
        for r in yan_urun_rows:
            sw = (r.s_warehouse or '').replace(' - FURISAN', '')
            tw = (r.t_warehouse or '').replace(' - FURISAN', '')
            print(f"{str(r.posting_date):<12} {r.voucher_no:<24} {r.actual_qty:>10.2f} {sw:<25} {tw:<25}")
            toplam_yan += r.actual_qty
        print("-" * 100)
        print(f"Toplam yan ürün olarak çıkan: {toplam_yan:,.2f} Kg")

    # Mevcut stok
    print(f"\n=== Mevcut Stok ===\n")
    bins = frappe.get_all("Bin",
        filters={"item_code": "YMV 0002", "actual_qty": ["!=", 0]},
        fields=["warehouse", "actual_qty"])
    if bins:
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"  {wh}: {b.actual_qty:,.2f} Kg")
    else:
        print("Stok yok")
