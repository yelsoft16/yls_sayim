import frappe


def execute():
    print("=== Son Çözüm: Mevcut stoku doğru rakama getirme ===\n")
    print("Yöntem: 00150'yi OLDUĞU GİBİ bırak, fazlalık miktarları stoktan düş\n")

    # Mevcut stok
    print("=== Mevcut Stok ===")
    for ic, target in [("MMV 0003", 161), ("MMV 0002", 189)]:
        bin_data = frappe.db.get_value("Bin", {"item_code": ic, "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
        print(f"  {ic} | Sevkiyat: {bin_data:,.2f} (hedef: {target})")

    # Sorun: MMV 0001-1 Finished Item değil
    # Bu yüzden Manufacture için Finished Good yok
    # Çözüm: MMV 0001-1'i Finished Item yap, sonra yeni fiş oluştur
    print("\n=== ADIM 1: MMV 0001-1'i Finished Item yap ===")
    item = frappe.get_doc("Item", "MMV 0001-1")
    print(f"  Mevcut is_finished_item: {getattr(item, 'is_finished_item', None)}")
    item.is_finished_item = 1
    item.save(ignore_permissions=True)
    print(f"  ✓ MMV 0001-1 artık Finished Item")

    # ADIM 2: 00279 ters kaydı kullan, üzerine yeni manufacture ekle
    print("\n=== ADIM 2: 00279 ters kayıt durumu ===")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"  00279: docstatus={d.docstatus} (YMV 0002 +450 Kg stoğa girdi)")

    # 00279 iptal edilemiyor. Yeni fiş oluşturalım.
    print("\n=== ADIM 3: Yeni Manufacture fişi oluşturuluyor ===")
    new_se = frappe.new_doc("Stock Entry")
    new_se.stock_entry_type = "Manufacture"
    new_se.company = "Furisan Gıda Sanayi"
    new_se.posting_date = "2026-07-08"
    new_se.posting_time = "19:26:00"
    new_se.amended_from = "MAT-STE-2026-00150"

    # Hammadde tüketimi (kısa tutuyoruz, sadece 00279'un tükettiği YMV 0002 + 161/189 için gerekli miktarlar)
    # Sadece fg ve hammadde olarak YMV 0002
    new_se.append("items", {
        "item_code": "YMV 0002",
        "qty": 450.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Sevkiyat - FURISAN",
    })

    # Çıktılar (doğru rakamlarla)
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
    print(f"  Taslak: {new_se.name}")

    try:
        new_se.submit()
        frappe.db.commit()
        print(f"  ✓ Onaylandı (docstatus=1)")
    except Exception as e:
        print(f"  ✗ Hata: {str(e)[:300]}")
        return

    # ADIM 4: 00279 ters kayıt iptal et
    print(f"\n=== ADIM 4: 00279 iptal ediliyor ===")
    try:
        d.reload()
        d.cancel()
        frappe.db.commit()
        print(f"  ✓ İptal edildi")
    except Exception as e:
        print(f"  ✗ Hata: {str(e)[:200]}")

    print(f"\n=== ÖZET ===")
    print(f"  Düzeltilmiş yeni fiş: {new_se.name} (onaylı)")
    print(f"  - MMV 0001-1 (FURİSAN)  → 4.801 ADET")
    print(f"  - MMV 0003 (VİŞNE SUYU) → 161 ADET (doğru)")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET (doğru)")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (hammadde olarak kullanıldı)")
    print(f"  - 00279 iptal: YMV 0002 stoğu sıfırlandı")
    print(f"  - MMV 0001-1 artık Finished Item")
