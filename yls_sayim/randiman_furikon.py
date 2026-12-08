import frappe


def execute():
    print("=== MMV 0007 (FURİKON) Detaylı Randıman Analizi ===\n")
    print("Yöntem:")
    print("  1. Direkt hammadde kullanımı (HMV 0001, HMV 0002, YMV 0002, TM 0001)")
    print("  2. Yarı mamul olarak geri dönüşüm (YMV 0002 → MMV 0007)")
    print("  3. Çıktı: MMV 0007 + MMV 0001-1 birlikte üretilen iş emirleri\n")

    # 2026 yılı MMV 0007 üretimleri
    uretim_fisleri = frappe.db.sql("""
        SELECT ste.name AS fis, ste.posting_date, ste.work_order, wo.qty AS wo_qty
        FROM `tabStock Entry` ste
        LEFT JOIN `tabWork Order` wo ON wo.name = ste.work_order
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND ste.name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code = 'MMV 0007')
        ORDER BY ste.posting_date ASC
    """, as_dict=True)

    if not uretim_fisleri:
        print("MMV 0007 üretimi bulunamadı.")
        return

    print(f"Toplam {len(uretim_fisleri)} üretim fişi var.\n")

    # Her fiş için detay
    print("="*120)
    toplam_mmv0007 = 0
    toplam_mmv0001_1 = 0
    toplam_direkt_visne = 0
    toplam_yari_mamul = 0
    toplam_sarj = 0

    for fis in uretim_fisleri:
        print(f"\n--- {fis.fis} (WO: {fis.work_order or '-'}, Tarih: {fis.posting_date}) ---")
        # Bu fişteki tüm satırlar
        satirlar = frappe.db.sql("""
            SELECT item_code, item_name, qty, stock_uom, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
            ORDER BY idx ASC
        """, (fis.fis,), as_dict=True)

        mmv0007_qty = 0
        mmv0001_1_qty = 0
        direkt_visne_kg = 0
        yari_mamul_kg = 0
        sarj = 0

        for r in satirlar:
            wh_from = (r.s_warehouse or '').replace(' - FURISAN', '')
            wh_to = (r.t_warehouse or '').replace(' - FURISAN', '')
            print(f"  {r.item_code:<14} {r.item_name[:35]:<35} {r.qty:>10,.2f} {r.stock_uom or '':<6} {wh_from:<20} -> {wh_to}")

            # Çıktı
            if r.item_code == "MMV 0007" and r.t_warehouse:
                mmv0007_qty += r.qty
            if r.item_code == "MMV 0001-1" and r.t_warehouse:
                mmv0001_1_qty += r.qty
            # Direkt vişne hammadde (Hammadde deposundan)
            if r.s_warehouse and "Hammadde" in (r.s_warehouse or ""):
                if r.item_code in ["HMV 0001", "HMV 0002", "TM 0001"]:
                    direkt_visne_kg += r.qty
            # Yarı mamul (Yarı Mamül veya Üretim Depo'dan)
            if r.s_warehouse and ("Yarı Mamül" in (r.s_warehouse or "") or "Uretim Depo" in (r.s_warehouse or "")):
                if r.item_code == "YMV 0002":
                    yari_mamul_kg += r.qty
            # Şurup (yarı mamul, vişne şurubu)
            if r.s_warehouse and "Yarı Mamül" in (r.s_warehouse or ""):
                if r.item_code in ["YMM 0001", "YMM 0002", "YMV 0002"]:
                    yari_mamul_kg += r.qty  # bunu ayrı saymak lazım

        print(f"  --> MMV 0007 (FURİKON): {mmv0007_qty:,.0f} ADET")
        print(f"  --> MMV 0001-1 (FURİSAN): {mmv0001_1_qty:,.0f} ADET")
        print(f"  --> Direkt Hammadde: {direkt_visne_kg:,.2f} Kg")
        print(f"  --> Yarı Mamul (YMV 0002 / şurup): {yari_mamul_kg:,.2f} Kg")

        toplam_mmv0007 += mmv0007_qty
        toplam_mmv0001_1 += mmv0001_1_qty
        toplam_direkt_visne += direkt_visne_kg
        toplam_yari_mamul += yari_mamul_kg

    print(f"\n{'='*120}")
    print("=== GENEL TOPLAM ===\n")
    print(f"MMV 0007 (FURİKON) üretimi     : {toplam_mmv0007:,.0f} ADET")
    print(f"MMV 0001-1 (FURİSAN) üretimi   : {toplam_mmv0001_1:,.0f} ADET")
    print(f"Toplam mamul çıktı             : {(toplam_mmv0007 + toplam_mmv0001_1):,.0f} ADET")
    print(f"")
    print(f"Direkt hammadde (Hammadde dep.) : {toplam_direkt_visne:,.2f} Kg")
    print(f"Yarı mamul (YMV 0002 vs.)       : {toplam_yari_mamul:,.2f} Kg")
    print(f"Toplam vişne girdi             : {(toplam_direkt_visne + toplam_yari_mamul):,.2f} Kg")
    print(f"")

    # Randıman
    toplam_visne = toplam_direkt_visne + toplam_yari_mamul
    toplam_mamul = toplam_mmv0007 + toplam_mmv0001_1

    if toplam_visne > 0 and toplam_mamul > 0:
        randiman = (toplam_mamul / toplam_visne) * 100
        print(f"Randıman (tüm ürünler)        : {randiman:.2f}%")
        print(f"1 Kg vişne = {toplam_mamul/toplam_visne:.4f} adet mamul")

    # Sadece FURİKON bazında
    print(f"\n=== SADECE FURİKON Bazında ===\n")
    if toplam_visne > 0 and toplam_mmv0007 > 0:
        randiman_k = (toplam_mmv0007 / toplam_visne) * 100
        print(f"FURİKON randıman (sadece)      : {randiman_k:.2f}%")
        print(f"1 Kg vişne = {toplam_mmv0007/toplam_visne:.4f} adet FURİKON")
        print(f"1 adet FURİKON = {toplam_visne/toplam_mmv0007:.4f} Kg vişne")
