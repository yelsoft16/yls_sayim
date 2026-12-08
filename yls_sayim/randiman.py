import frappe


def execute():
    print("=== K ve B Kodlu VİŞNE KONSERVE Randımanı ===\n")
    print("Yöntem: Her iş emri için (Girdi hammadde / Çıktı mamul) * 100\n")

    # K ve B kodlu ürünler (sizin terminolojinizde)
    # Genelde K = Konserve (Tenekede), B = Bidon / büyük ambalaj
    # Sizin sistemde MMV 0001-1 (FURİSAN) ve MMV 0007 (FURİKON) ana vişne konservesi

    targets = [
        ("MMV 0001-1", "K - FURİSAN Vişne Konservesi 5/1"),
        ("MMV 0007", "K - FURİKON Vişne Konservesi 5/1"),
        ("MMV 0001", "K - Eski kod Vişne Konservesi 5/1"),
        ("MMV 0004", "K - Vişne Konservesi 1/1"),
        ("MMV 0014", "K - Şekersiz Vişne Püreli Dolgu 5/1"),
        ("MMV 0016", "K - Premium Vişne 6/1 KOVA"),
    ]

    # Hammadde olarak kullanılan vişne ürünleri
    hammadde_kodlar = ["HMV 0001", "HMV 0002", "YMV 0001", "YMV 0002", "HMDV 0001", "HMDV 0002",
                       "TM 0001", "YMM 0001", "YMM 0002"]

    # Her hedef ürün için BOM'daki hammadde kodları
    print("=== Hedef Ürünler ve Randıman Hesabı ===\n")

    for kod, ad in targets:
        if not frappe.db.exists("Item", kod):
            continue

        item = frappe.get_doc("Item", kod)
        print(f"--- {kod} : {ad} ---")
        print(f"  Ürün: {item.item_name} | {item.stock_uom}")

        # Aktif BOM
        boms = frappe.get_all("BOM",
            filters={"item": kod, "is_active": 1, "docstatus": 1},
            fields=["name", "is_default"],
            order_by="is_default desc, creation desc")
        if not boms:
            print("  Aktif BOM yok\n")
            continue

        # Default BOM'u seç
        bom_name = boms[0].name
        bom = frappe.get_doc("BOM", bom_name)
        print(f"  BOM: {bom.name} | default: {bom.is_default}")

        # 2026 üretimi
        uretim_rows = frappe.db.sql("""
            SELECT IFNULL(SUM(sed.qty), 0) AS toplam
            FROM `tabStock Entry Detail` sed
            INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
            WHERE ste.stock_entry_type = 'Manufacture'
              AND ste.docstatus = 1
              AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
              AND sed.item_code = %s
        """, (kod,), as_dict=True)[0]
        toplam_uretim = uretim_rows.toplam or 0
        print(f"  2026 üretim miktarı: {toplam_uretim:,.0f} {item.stock_uom}")

        # Hammadde kullanımı (BOM'daki hammadde oranı × üretim)
        print(f"  BOM hammadde oranları (birim mamul başına):")
        hammadde_toplam_kg = 0
        for row in bom.items:
            if row.item_code in hammadde_kodlar or "VİŞNE" in (row.item_name or "").upper() or "KİRAZ" in (row.item_name or "").upper():
                # Ürünün birimi Kg mi?
                uom = frappe.db.get_value("Item", row.item_code, "stock_uom") or ""
                if uom == "Kg":
                    oran = row.qty
                    toplam_kg = oran * toplam_uretim
                    hammadde_toplam_kg += toplam_kg
                    print(f"    {row.item_code} ({row.item_name}): {oran} × {toplam_uretim:.0f} = {toplam_kg:,.2f} Kg")

        # Randıman hesabı
        if hammadde_toplam_kg > 0 and toplam_uretim > 0:
            kg_basi_adet = hammadde_toplam_kg / toplam_uretim
            adet_basi_kg = toplam_uretim / hammadde_toplam_kg
            print(f"  --> Toplam hammadde: {hammadde_toplam_kg:,.2f} Kg")
            print(f"  --> Randıman: {adet_basi_kg*100:.2f}% (her 1 Kg hammadde = {adet_basi_kg:.4f} adet mamul)")
            print(f"  --> {hammadde_toplam_kg/toplam_uretim:.4f} Kg hammadde 1 adet mamul için")
        print()

    # Gerçek kullanımı Stock Ledger'dan çekmek daha sağlıklı
    print("="*100)
    print("\n=== GERÇEK Hammadde Kullanımı (Stok Ledger'dan, 2026 Üretimleri) ===\n")

    # Üretim fişlerinin tüketim satırlarını çek
    for kod, ad in targets:
        if not frappe.db.exists("Item", kod):
            continue

        # Bu üründen üretilen her Manufacture fişinin tüketim satırlarını çek
        hammadde_toplam = {}
        toplam_uretim = 0

        uretimler = frappe.db.sql("""
            SELECT ste.name AS se, sed.qty AS fg_qty
            FROM `tabStock Entry` ste
            INNER JOIN `tabStock Entry Detail` sed ON sed.parent = ste.name
            WHERE ste.stock_entry_type = 'Manufacture'
              AND ste.docstatus = 1
              AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
              AND sed.item_code = %s
        """, (kod,), as_dict=True)

        if not uretimler:
            continue

        for u in uretimler:
            toplam_uretim += u.fg_qty
            # Bu fişin tüketim satırları (s_warehouse dolu, t_warehouse boş)
            tuketimler = frappe.db.sql("""
                SELECT item_code, item_name, qty, stock_uom
                FROM `tabStock Entry Detail`
                WHERE parent = %s AND s_warehouse IS NOT NULL AND t_warehouse IS NULL
            """, (u.se,), as_dict=True)
            for t in tuketimler:
                key = (t.item_code, t.item_name, t.stock_uom)
                hammadde_toplam[key] = hammadde_toplam.get(key, 0) + t.qty

        if not hammadde_toplam:
            continue

        print(f"\n--- {kod} : {ad} ---")
        print(f"Toplam üretim: {toplam_uretim:,.2f}")

        toplam_visne_kg = 0
        for (ic, iname, iuom), qty in hammadde_toplam.items():
            print(f"  {ic} ({iname}): {qty:,.2f} {iuom}")
            if iuom == "Kg" and "VİŞNE" in (iname or "").upper():
                toplam_visne_kg += qty

        if toplam_uretim > 0 and toplam_visne_kg > 0:
            print(f"  --> Toplam vişne kullanımı: {toplam_visne_kg:,.2f} Kg")
            randiman = (toplam_uretim / toplam_visne_kg) * 100
            print(f"  --> Randıman: {randiman:.2f}%")
            print(f"  --> 1 adet mamul için {toplam_visne_kg/toplam_uretim:.4f} Kg vişne gerekiyor")
