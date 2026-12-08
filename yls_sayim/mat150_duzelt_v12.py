import frappe


def execute():
    print("=== MAT-STE-2026-00150 Düzeltme v12 (Doğru Çözüm) ===\n")

    # 1. 00279 ters kayıt durumunu kontrol et
    try:
        d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
        print(f"00279 durum: docstatus={d.docstatus}")
    except:
        d = None
        print("00279 yok")

    # 2. MAT-STE-2026-00279 zaten ters kayıt olarak duruyorsa, onu tam ters kayıt olarak kullanıp
    #    yeni manufacture fişini açabiliriz
    # 00279: YMV 0002 +450 Kg (Sevkiyat) — bu zaten gerçek stoğu yansıtıyor

    # 3. Yeni Manufacture fişi oluştur
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")

    new_se = frappe.new_doc("Stock Entry")
    new_se.stock_entry_type = "Manufacture"
    new_se.company = se150.company
    new_se.posting_date = se150.posting_date
    new_se.posting_time = se150.posting_time
    new_se.amended_from = "MAT-STE-2026-00150"

    # Sadece 3 fg ürünü (ana ürün + 2 by product)
    # MMV 0001-1 → 4801 ADET (ana ürün, batch'siz)
    # MMV 0003 → 161 ADET
    # MMV 0002 → 189 ADET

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

    # Hammadde tüketimi (YMV 0002 zaten 00279'da stoğa girdi)
    new_se.append("items", {
        "item_code": "HMV 0002",
        "qty": 18677.0,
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
        "item_code": "HM SU",
        "qty": 4080.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Hammadde - FURISAN",
    })

    new_se.save(ignore_permissions=True)
    print(f"Taslak: {new_se.name}")

    new_se.submit()
    frappe.db.commit()
    print(f"Onaylandı: {new_se.name} (docstatus=1)")

    # 4. 00279 ters kayıt iptal et (stok tekrar sıfırlansın)
    print(f"\n00279 iptal ediliyor (ters kayıt)...")
    if d and d.docstatus == 1:
        d.cancel()
        frappe.db.commit()
        print(f"   ✓ İptal edildi")

    print(f"\n=== ÖZET ===")
    print(f"  Düzeltilmiş fiş: {new_se.name} (onaylı)")
    print(f"    - MMV 0001-1 (FURİSAN)  → 4.801 ADET")
    print(f"    - MMV 0003 (VİŞNE SUYU) → 161 ADET")
    print(f"    - MMV 0002 (VİŞNE PÜRE) → 189 ADET")
    print(f"    - YMV 0002 (2. BOY VİŞNE) → 450 Kg")
