import frappe


def execute():
    fis_no = "MAT-STE-2026-00150"
    print(f"=== {fis_no} Düzeltme İşlemi ===\n")

    se = frappe.get_doc("Stock Entry", fis_no)
    print(f"Belge durumu: docstatus={se.docstatus}\n")

    if se.docstatus == 2:
        print("Belge zaten iptal edilmiş.")
        return

    # Adım 1: Parti geri yükle - YMV 0002 batch 2026/189 → 450 Kg stoğa geri
    print("ADIM 1: YMV 0002 batch 2026/189 stoğa geri konuyor...")
    reversal = frappe.get_doc({
        "doctype": "Stock Entry",
        "stock_entry_type": "Material Receipt",
        "company": se.company,
        "posting_date": "2026-07-08",
        "items": [{
            "item_code": "YMV 0002",
            "qty": 450.0,
            "t_warehouse": "Sevkiyat - FURISAN",
            "stock_uom": "Kg",
            "uom": "Kg",
            "conversion_factor": 1.0,
            "basic_rate": 0.0,
        }]
    })
    reversal.insert(ignore_permissions=True)
    reversal.submit()
    frappe.db.commit()
    print(f"   ✓ Ters kayıt: {reversal.name}")

    # Adım 2: MAT-STE-2026-00150'yi iptal et
    print("\nADIM 2: Asıl fiş iptal ediliyor...")
    se.reload()
    se.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi. docstatus={se.docstatus}")

    # Adım 3: Ters kayıt iptal et (geri alınmaması için)
    print("\nADIM 3: Ters kayıt iptal ediliyor (eski hali geri gelecek)...")
    reversal.reload()
    reversal.cancel()
    frappe.db.commit()
    print(f"   ✓ Ters kayıt iptal edildi")

    # Adım 4: Düzeltilmiş yeni fiş oluştur
    print("\nADIM 4: Düzeltilmiş fiş oluşturuluyor (Amend)...")
    se.reload()
    amended = frappe.copy_doc(se)
    amended.docstatus = 0
    amended.amended_from = fis_no

    # Yan ürün düzeltmesi
    for row in amended.items:
        if row.item_code == "MMV 0003":
            row.qty = 161
            print(f"   MMV 0003 → 161 ADET")
        elif row.item_code == "MMV 0002":
            row.qty = 189
            print(f"   MMV 0002 → 189 ADET")

    amended.save(ignore_permissions=True)
    print(f"   ✓ Taslak: {amended.name}")

    # Adım 5: Yeni fişi onayla
    print("\nADIM 5: Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı. docstatus={amended.docstatus}")

    print(f"\n=== ÖZET ===")
    print(f"Eski fiş (iptal)      : {fis_no}")
    print(f"Geçici ters kayıt     : {reversal.name} (iptal edildi)")
    print(f"Yeni düzeltilmiş fiş  : {amended.name} (onaylı)")
    print(f"  - MMV 0003 (VİŞNE SUYU)  → 161 ADET (önceki 288,06)")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET (önceki 288,06)")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (değişmedi)")
