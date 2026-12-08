import frappe


def execute():
    print("=== MAT-STE-2026-00150 Düzeltme v8 (Final) ===\n")

    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    se277 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00277")
    reco94 = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00094")

    # ADIM 1: MAT-STE-2026-00277 iptal (test ters kayıt)
    print("ADIM 1: MAT-STE-2026-00277 iptal...")
    se277.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 2: MAT-RECO-2026-00094 iptal (14 Temmuz MMV 0003 sayımı)
    print("\nADIM 2: MAT-RECO-2026-00094 iptal...")
    reco94.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 3: YMV 0002 batch 2026/189 stoğa geri (önceki test kayıtları temizlendi)
    print("\nADIM 3: YMV 0002 batch 2026/189 stoğa geri (450 Kg)...")
    reversal = frappe.get_doc({
        "doctype": "Stock Entry",
        "stock_entry_type": "Material Receipt",
        "company": "Furisan Gıda Sanayi",
        "posting_date": "2026-07-08",
        "items": [{
            "item_code": "YMV 0002",
            "qty": 450.0,
            "t_warehouse": "Sevkiyat - FURISAN",
            "stock_uom": "Kg",
            "uom": "Kg",
            "conversion_factor": 1.0,
            "basic_rate": 0.0,
            "batch_no": "YMV 0002-2026/189",
        }]
    })
    reversal.insert(ignore_permissions=True)
    reversal.submit()
    frappe.db.commit()
    print(f"   ✓ Ters kayıt: {reversal.name}")

    # ADIM 4: MAT-STE-2026-00150 iptal
    print("\nADIM 4: MAT-STE-2026-00150 iptal...")
    se150.reload()
    se150.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 5: Ters kayıt iptal (geri al)
    print("\nADIM 5: Ters kayıt iptal...")
    reversal.reload()
    reversal.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 6: Yeni düzeltilmiş fiş oluştur
    print("\nADIM 6: Düzeltilmiş yeni fiş oluşturuluyor...")
    se150.reload()
    amended = frappe.copy_doc(se150)
    amended.docstatus = 0
    amended.amended_from = "MAT-STE-2026-00150"

    for row in amended.items:
        if row.item_code == "MMV 0003":
            row.qty = 161
            print(f"   MMV 0003 → 161 ADET")
        elif row.item_code == "MMV 0002":
            row.qty = 189
            print(f"   MMV 0002 → 189 ADET")

    amended.save(ignore_permissions=True)
    print(f"   ✓ Taslak: {amended.name}")

    # ADIM 7: Onayla
    print("\nADIM 7: Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı (docstatus=1)")

    print(f"\n=== ÖZET ===")
    print(f"Eski fiş (iptal)      : MAT-STE-2026-00150")
    print(f"Yeni düzeltilmiş fiş  : {amended.name} (onaylı)")
    print(f"  - MMV 0003 (VİŞNE SUYU)  → 161 ADET (önceki 288,06)")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET (önceki 288,06)")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (değişmedi)")
    print(f"")
    print(f"İptal edilenler:")
    print(f"  - MAT-STE-2026-00277, 00276, 00275 (geçici ters kayıtlar)")
    print(f"  - MAT-RECO-2026-00096 (17 Temmuz MMV 0002 sayımı)")
    print(f"  - MAT-RECO-2026-00094 (14 Temmuz MMV 0003 sayımı)")
    print(f"")
    print(f"DİKKAT: Sayım fişleri iptal edildi! 14 ve 17 Temmuz sayımlarını tekrar yapmanız gerekebilir.")
