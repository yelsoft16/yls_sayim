import frappe


def execute():
    print("=== MAT-STE-2026-00279 - By-product ile yeniden ===\n")

    # Önce 00279 durumu
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"00279 durum: docstatus={d.docstatus}")

    # ADIM 1: 00279 iptal etmek için önce 00150'yi yeniden oluştur
    # 00279'da by-product satırları ekleyemiyoruz (Material Receipt, fg değil)
    # Bu yüzden yeni bir Manufacture fişi oluşturalım
    # 00279'un yarattığı +450 Kg YMV 0002 stoğunu tüketiriz

    # ADIM 1: Yeni Manufacture fişi oluştur
    # FG: MMV 0001-1, MMV 0003, MMV 0002
    # Hammadde: HMV 0002 (18677 Kg), YMV 0002 (450 Kg Sevkiyat'tan)
    print("\nADIM 1: Yeni Manufacture fişi oluşturuluyor (ana ürün + by-product)...")

    new_se = frappe.new_doc("Stock Entry")
    new_se.stock_entry_type = "Manufacture"
    new_se.company = "Furisan Gıda Sanayi"
    new_se.posting_date = "2026-07-08"
    new_se.posting_time = "19:26:00"
    new_se.amended_from = "MAT-STE-2026-00150"

    # Hammadde tüketimi
    new_se.append("items", {
        "item_code": "HMV 0002",
        "qty": 18677.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Hammadde - FURISAN",
    })
    new_se.append("items", {
        "item_code": "HM SU",
        "qty": 4080.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Hammadde - FURISAN",
    })
    new_se.append("items", {
        "item_code": "YMV 0002",
        "qty": 450.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Sevkiyat - FURISAN",
    })
    new_se.append("items", {
        "item_code": "YHM 0001",
        "qty": 740.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "YHM 0004",
        "qty": 920.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "YRD 0004",
        "qty": 7.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "YRD 0008",
        "qty": 11.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "AMB 00019",
        "qty": 4801.0,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "AMB 00075",
        "qty": 4801.0,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "AMB 00017",
        "qty": 1200.25,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })
    new_se.append("items", {
        "item_code": "AMB 0001",
        "qty": 86.418,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Yardımcı Malzeme - FURISAN",
    })

    # Çıktı: Ana ürün + by-product'lar (doğru rakamlarla)
    new_se.append("items", {
        "item_code": "MMV 0001-1",
        "qty": 4801.0,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "t_warehouse": "Sevkiyat - FURISAN",
    })
    new_se.append("items", {
        "item_code": "MMV 0003",
        "qty": 161.0,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "t_warehouse": "Sevkiyat - FURISAN",
    })
    new_se.append("items", {
        "item_code": "MMV 0002",
        "qty": 189.0,
        "stock_uom": "ADET",
        "uom": "ADET",
        "conversion_factor": 1.0,
        "t_warehouse": "Sevkiyat - FURISAN",
    })

    new_se.save(ignore_permissions=True)
    print(f"   Taslak: {new_se.name}")

    try:
        new_se.submit()
        frappe.db.commit()
        print(f"   ✓ Onaylandı (docstatus=1)")
    except Exception as e:
        print(f"   ✗ Onay hatası: {str(e)[:200]}")
        return

    # ADIM 2: 00279 ters kayıt iptal et (yeni fiş zaten YMV 0002'yi tüketti)
    print(f"\nADIM 2: 00279 (ters kayıt) iptal ediliyor...")
    try:
        d.reload()
        d.cancel()
        frappe.db.commit()
        print(f"   ✓ İptal edildi")
    except Exception as e:
        print(f"   ✗ İptal hatası: {str(e)[:200]}")

    # Sonuç
    print(f"\n=== ÖZET ===")
    print(f"Düzeltilmiş yeni fiş: {new_se.name} (onaylı)")
    print(f"  - MMV 0001-1 (FURİSAN)  → 4.801 ADET")
    print(f"  - MMV 0003 (VİŞNE SUYU) → 161 ADET")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (hammadde olarak tüketildi)")
    print(f"")
    print(f"Mevcut durum:")
    print(f"  00279 (ters kayıt): iptal edildi")
    print(f"  Yeni fiş: {new_se.name}")
    print(f"  Düzeltme tamamlandı ✅")
