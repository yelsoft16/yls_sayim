import frappe


def execute():
    print("=== ŞEFTALİ RANDIMAN (Düzeltilmiş) ===\n")

    # Sadece MMŞ 0001 (5/1 şeftali konservesi) - en yaygın ürün
    target = "MMŞ 0001"
    target_name = "ŞEFTALİ KONSERVE 5/1 Kg TNK"

    # Bu ürünün ÜRETİM fişlerini bul
    fisler = frappe.db.sql("""
        SELECT ste.name AS fis, ste.posting_date, ste.work_order
        FROM `tabStock Entry` ste
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = ste.name
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sed.item_code = %s
          AND sed.t_warehouse IS NOT NULL
        ORDER BY ste.posting_date ASC
    """, (target,), as_dict=True)

    print(f"=== {target} ({target_name}) Üretim Fişleri ===\n")
    print(f"Toplam {len(fisler)} üretim fişi\n")

    toplam_mamul = 0
    toplam_direkt_seftali = 0  # Hammadde depodan
    toplam_yari_mamul = 0  # Yarı mamul geri dönüş (YMM 0009, YMŞ 0001)

    for f in fisler:
        print(f"--- {f.fis} | {f.posting_date} | WO: {f.work_order} ---")
        satirlar = frappe.db.sql("""
            SELECT item_code, item_name, qty, stock_uom, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
            ORDER BY idx ASC
        """, (f.fis,), as_dict=True)

        mm = 0
        direkt = 0
        yari = 0

        for r in satirlar:
            sw = (r.s_warehouse or '').replace(' - FURISAN', '')
            tw = (r.t_warehouse or '').replace(' - FURISAN', '')
            print(f"  {r.item_code:<14} {(r.item_name or '')[:30]:<30} {r.qty:>10,.2f} {r.stock_uom or '':<6} {sw:<20} -> {tw}")

            # Çıktı
            if r.item_code == target and r.t_warehouse:
                mm += r.qty
            # Direkt şeftali (Hammadde deposundan)
            if r.s_warehouse and "Hammadde" in r.s_warehouse:
                if r.item_code in ("HMŞ 0001", "TM 0002"):  # direkt hammadde
                    direkt += r.qty
            # Yarı mamul (Yarı Mamül veya Üretim Depo'dan)
            if r.s_warehouse and ("Yarı Mamül" in r.s_warehouse or "Uretim Depo" in r.s_warehouse or "Üretim Depo" in r.s_warehouse):
                if r.item_code in ("YMM 0009", "YMŞ 0001", "YMM 0001"):  # yarı mamul
                    yari += r.qty

        print(f"  --> {target}: {mm:,.0f} ADET | Direkt şeftali: {direkt:,.2f} Kg | Yarı mamul: {yari:,.2f} Kg\n")
        toplam_mamul += mm
        toplam_direkt_seftali += direkt
        toplam_yari_mamul += yari

    print(f"=== GENEL TOPLAM ===\n")
    print(f"Toplam {target} üretimi  : {toplam_mamul:,.0f} ADET")
    print(f"Toplam direkt şeftali    : {toplam_direkt_seftali:,.2f} Kg (Hammadde'den)")
    print(f"Toplam yarı mamul        : {toplam_yari_mamul:,.2f} Kg")
    print(f"Toplam şeftali girdi     : {(toplam_direkt_seftali + toplam_yari_mamul):,.2f} Kg")
    print()

    if toplam_mamul > 0:
        if toplam_direkt_seftali > 0:
            r1 = (toplam_mamul / toplam_direkt_seftali) * 100
            print(f"Sadece direkt şeftali ile randıman: {r1:.2f}%")
            print(f"  1 kutu = {toplam_direkt_seftali/toplam_mamul:.4f} Kg şeftali")
            print()

        toplam_seftali = toplam_direkt_seftali + toplam_yari_mamul
        if toplam_seftali > 0:
            r2 = (toplam_mamul / toplam_seftali) * 100
            print(f"Direkt + yarı mamul ile randıman: {r2:.2f}%")
            print(f"  1 kutu = {toplam_seftali/toplam_mamul:.4f} Kg")
