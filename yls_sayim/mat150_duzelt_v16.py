import frappe


def execute():
    print("=== Cache temizleme ve yeni deneme ===\n")

    # Cache temizle
    frappe.clear_cache(doctype="Item")
    frappe.clear_cache(doctype="Stock Entry")
    print("Cache temizlendi")

    # MMV 0001-1 durumu
    item = frappe.get_doc("Item", "MMV 0001-1")
    print(f"MMV 0001-1 is_finished_item: {item.is_finished_item}")
    print(f"  Item Group: {item.item_group}")

    # Eğer is_finished_item None ise set et
    if not item.is_finished_item:
        item.is_finished_item = 1
        item.save(ignore_permissions=True)
        frappe.db.commit()
        print("  ✓ is_finished_item=1 set edildi")

    # Cache tekrar temizle
    frappe.clear_cache(doctype="Item")

    # Şimdi 00279 iptal et (YMV 0002 part 2026/189 stoğu sıfırlansın)
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"\n00279 iptal: docstatus={d.docstatus}")
    d.cancel()
    frappe.db.commit()
    print(f"  ✓ İptal edildi (YMV 0002 batch 2026/189 stoğu sıfırlandı)")

    # Şimdi yeni manufacture fişi
    print("\n=== Yeni Manufacture fişi oluşturuluyor ===\n")
    new_se = frappe.new_doc("Stock Entry")
    new_se.stock_entry_type = "Manufacture"
    new_se.company = "Furisan Gıda Sanayi"
    new_se.posting_date = "2026-07-08"
    new_se.posting_time = "19:26:00"
    new_se.amended_from = "MAT-STE-2026-00150"

    # Hammadde (basit tutarak)
    new_se.append("items", {
        "item_code": "YMV 0002",
        "qty": 450.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Sevkiyat - FURISAN",
    })
    # Çıktılar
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
    print(f"Taslak: {new_se.name}")

    try:
        new_se.submit()
        frappe.db.commit()
        print(f"✓ Onaylandı: {new_se.name}")
    except Exception as e:
        print(f"✗ Hata: {str(e)[:300]}")
        return

    print(f"\n=== ÖZET ===")
    print(f"  Düzeltilmiş yeni fiş: {new_se.name} (onaylı)")
    print(f"  - MMV 0001-1 (FURİSAN)  → 4.801 ADET")
    print(f"  - MMV 0003 (VİŞNE SUYU) → 161 ADET")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET")
    print(f"  - YMV 0002 → 450 Kg tüketildi (hammadde olarak)")
    print(f"  - 00279 iptal edildi")
