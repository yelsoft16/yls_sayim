import frappe


def execute():
    print("=== Doğru Çözüm: Batch 2026/189 stoğu önce artırılacak ===\n")

    # ADIM 1: Batch 2026/189 stoğa geri koy (450 Kg, Sevkiyat)
    print("ADIM 1: YMV 0002 batch 2026/189 stoğa geri konuyor (450 Kg)...")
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
    print(f"   ✓ Ters kayıt oluşturuldu: {reversal.name} (docstatus=1)")

    # ADIM 2: Asıl fişi iptal et
    print("\nADIM 2: MAT-STE-2026-00150 iptal ediliyor...")
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    se150.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi (docstatus=2)")

    # ADIM 3: Ters kayıt iptal et (geri almak için)
    print("\nADIM 3: Ters kayıt (reversal) iptal ediliyor...")
    reversal.reload()
    reversal.cancel()
    frappe.db.commit()
    print(f"   ✓ Ters kayıt iptal edildi")

    # ADIM 4: Yeni düzeltilmiş fiş oluştur
    print("\nADIM 4: Düzeltilmiş yeni fiş oluşturuluyor...")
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

    # ADIM 5: Onayla
    print("\nADIM 5: Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı (docstatus=1)")

    # Son durum
    print(f"\n=== Son Durum ===")
    print(f"Eski fiş: MAT-STE-2026-00150 (iptal)")
    print(f"Yeni fiş: {amended.name} (onaylı)")
    print(f"  - MMV 0003 (VİŞNE SUYU)  → 161 ADET")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (değişmedi)")
