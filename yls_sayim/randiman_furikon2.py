import frappe


def execute():
    print("=== MMV 0007 (FURİKON) Detaylı Randıman Analizi ===\n")
    print("Yöntem: Direkt hammadde + Yarı mamul (YMV 0002) dahil edilerek randıman\n")

    uretim_fisleri = frappe.db.sql("""
        SELECT ste.name AS fis, ste.posting_date, ste.work_order
        FROM `tabStock Entry` ste
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND ste.name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code = 'MMV 0007')
        ORDER BY ste.posting_date ASC
    """, as_dict=True)

    if not uretim_fisleri:
        print("Üretim fişi bulunamadı.")
        return

    toplam_mmv0007 = 0
    toplam_mmv0001_1 = 0
    toplam_direkt_visne = 0  # Hammadde deposundan
    toplam_yari_mamul = 0  # Yarı Mamül / Üretim Depo'dan (YMV 0002, YMM 0001)
    toplam_hm_su = 0

    for fis in uretim_fisleri:
        satirlar = frappe.db.sql("""
            SELECT item_code, item_name, qty, stock_uom, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
        """, (fis.fis,), as_dict=True)

        mmv0007 = 0
        mmv0001_1 = 0
        direkt = 0
        yari = 0
        hm_su = 0

        for r in satirlar:
            if r.item_code == "MMV 0007" and r.t_warehouse:
                mmv0007 += r.qty
            if r.item_code == "MMV 0001-1" and r.t_warehouse:
                mmv0001_1 += r.qty
            # Hammadde (Hammadde deposundan tüketilen)
            if r.s_warehouse and "Hammadde" in r.s_warehouse:
                if r.item_code in ["HMV 0001", "HMV 0002", "TM 0001"]:
                    direkt += r.qty
                if r.item_code == "HM SU":
                    hm_su += r.qty
            # Yarı mamul (Yarı Mamül veya Üretim Depo)
            if r.s_warehouse and ("Yarı Mamül" in r.s_warehouse or "Uretim Depo" in r.s_warehouse or "Üretim Depo" in r.s_warehouse):
                if r.item_code in ["YMV 0002", "YMM 0001", "YMM 0002"]:
                    yari += r.qty

        toplam_mmv0007 += mmv0007
        toplam_mmv0001_1 += mmv0001_1
        toplam_direkt_visne += direkt
        toplam_yari_mamul += yari
        toplam_hm_su += hm_su

    toplam_mamul = toplam_mmv0007 + toplam_mmv0001_1
    toplam_visne = toplam_direkt_visne + toplam_yari_mamul

    print(f"=== ÖZET ===\n")
    print(f"Üretim fiş sayısı       : {len(uretim_fisleri)}")
    print(f"")
    print(f"MMV 0007 (FURİKON) çıktı : {toplam_mmv0007:,.0f} ADET")
    print(f"MMV 0001-1 (FURİSAN) çıktı: {toplam_mmv0001_1:,.0f} ADET")
    print(f"TOPLAM mamul çıktı       : {toplam_mamul:,.0f} ADET")
    print(f"")
    print(f"--- Girdi (Hammadde) ---")
    print(f"HMV 0001 (VİŞNE)         : {0:,.0f} Kg (YOK)")
    print(f"HMV 0002 (SAPSIZ VİŞNE)  : {0:,.0f} Kg (direkt hammadde)")
    print(f"TM 0001 (ÇEKİRDEKSİZ)   : {0:,.0f} Kg (YOK)")
    print(f"Toplam direkt vişne      : {toplam_direkt_visne:,.2f} Kg")
    print(f"")
    print(f"--- Girdi (Yarı Mamul) ---")
    print(f"YMV 0002 (2. BOY VİŞNE)  : yarı mamul olarak geri dönüş")
    print(f"YMM 0001 (VİŞNE ŞURUBU)  : yarı mamul olarak geri dönüş")
    print(f"Toplam yarı mamul        : {toplam_yari_mamul:,.2f} Kg")
    print(f"")
    print(f"--- SU ---")
    print(f"Toplam HM SU             : {toplam_hm_su:,.2f} Kg")
    print(f"")
    print(f"=== RANDIMAN HESAPLARI ===\n")

    if toplam_mamul > 0:
        # Sadece direkt hammadde ile randıman
        if toplam_direkt_visne > 0:
            r1 = (toplam_mamul / toplam_direkt_visne) * 100
            print(f"Sadece direkt hammadde:")
            print(f"  Randıman = {toplam_mamul:,} / {toplam_direkt_visne:,.0f} × 100 = {r1:.2f}%")
            print(f"  1 Kg direkt hammadde = {toplam_mamul/toplam_direkt_visne:.4f} adet mamul")
            print(f"")

        # Direkt + yarı mamul ile randıman
        if toplam_visne > 0:
            r2 = (toplam_mamul / toplam_visne) * 100
            print(f"Direkt hammadde + Yarı mamul:")
            print(f"  Randıman = {toplam_mamul:,} / {toplam_visne:,.0f} × 100 = {r2:.2f}%")
            print(f"  1 Kg vişne = {toplam_mamul/toplam_visne:.4f} adet mamul")
            print(f"")

        # Sadece FURİKON bazında (direkt hammadde)
        if toplam_direkt_visne > 0 and toplam_mmv0007 > 0:
            r3 = (toplam_mmv0007 / toplam_direkt_visne) * 100
            print(f"Sadece FURİKON (direkt hammadde ile):")
            print(f"  Randıman = {toplam_mmv0007:,} / {toplam_direkt_visne:,.0f} × 100 = {r3:.2f}%")
            print(f"  1 Kg direkt hammadde = {toplam_mmv0007/toplam_direkt_visne:.4f} adet FURİKON")
            print(f"  1 adet FURİKON için {toplam_direkt_visne/toplam_mmv0007:.4f} Kg vişne")
            print(f"")

        # Sadece FURİKON bazında (tüm vişne)
        if toplam_visne > 0 and toplam_mmv0007 > 0:
            r4 = (toplam_mmv0007 / toplam_visne) * 100
            print(f"Sadece FURİKON (direkt + yarı mamul):")
            print(f"  Randıman = {toplam_mmv0007:,} / {toplam_visne:,.0f} × 100 = {r4:.2f}%")
            print(f"  1 Kg vişne = {toplam_mmv0007/toplam_visne:.4f} adet FURİKON")
            print(f"  1 adet FURİKON için {toplam_visne/toplam_mmv0007:.4f} Kg vişne")

    print(f"\n=== STANDART (BOM'a göre) BEKLENTİ ===")
    print(f"BOM: 1 adet FURİKON = 2,85 Kg vişne + 1,4 Kg şurup = 4,25 Kg")
    print(f"Bu da randımanı %23,5 yapar")
    print(f"Gerçek ölçüm: 1 adet = {toplam_direkt_visne/toplam_mmv0007:.4f} Kg (direkt hammadde)")
