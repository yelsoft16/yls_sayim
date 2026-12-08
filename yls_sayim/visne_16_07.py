import frappe


def execute():
    tarih = "2026-07-16"
    print(f"=== {tarih} tarihli vişne konserve / püre / suyu TÜM stok hareketleri ===\n")

    targets = ["MMV 0001-1", "MMV 0001", "MMV 0007", "MMV 0002", "MMV 0003", "MMV 0014", "YMV 001", "YMVP 0001"]
    placeholders = ",".join(["%s"] * len(targets))
    rows = frappe.db.sql(f"""
        SELECT
            sle.posting_date,
            sle.voucher_type,
            sle.voucher_no,
            sle.item_code,
            sle.actual_qty,
            sle.warehouse,
            sle.batch_no,
            sle.creation
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code IN ({placeholders})
          AND sle.posting_date = %s
          AND sle.is_cancelled = 0
        ORDER BY sle.item_code ASC, sle.creation ASC
    """, targets + [tarih], as_dict=True)

    if not rows:
        print("Bu tarihte hedef ürünler için hareket bulunamadı.")
        return

    print(f"Toplam hareket: {len(rows)}\n")
    print(f"{'Saat':<6} {'Voucher Türü':<18} {'Fiş No':<22} {'Ürün':<14} {'Miktar':>10} {'Depo':<25} {'Parti'}")
    print("-" * 110)

    grp_uretim = {}
    grp_toplam = {}
    for r in rows:
        saat = str(r.creation.time())[:5] if r.creation else "?"
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"{saat:<6} {r.voucher_type:<18} {r.voucher_no:<22} {r.item_code:<14} {r.actual_qty:>10.2f} {wh:<25} {r.batch_no or 'YOK'}")
        grp_toplam[(r.item_code)] = grp_toplam.get(r.item_code, 0) + r.actual_qty
        # sadece Manufacture üretim girişi
        if r.voucher_type == "Stock Entry" and r.actual_qty > 0:
            grp_uretim[r.item_code] = grp_uretim.get(r.item_code, 0) + r.actual_qty

    print("\n=== Bugün Net Hareket (Ürün Bazında) ===\n")
    for kod, qty in sorted(grp_toplam.items(), key=lambda x: -x[1]):
        print(f"  {kod:<14} Net: {qty:>10.2f}")

    print("\n=== Bugün Üretilenler (Sadece pozitif Manufacture girişi) ===\n")
    if grp_uretim:
        toplam = 0
        for kod, qty in sorted(grp_uretim.items(), key=lambda x: -x[1]):
            print(f"  {kod:<14} {qty:>10.2f}")
            toplam += qty
        print(f"\nBugün toplam üretim: {toplam:,.2f}")
    else:
        print("Bugün pozitif üretim hareketi yok.")
