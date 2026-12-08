import frappe


def execute():
    print("=== Tam Çözüm: Sayım İptal + Düzeltme ===\n")

    # ADIM 1: MAT-RECO-2026-00096 (sayım fişi) iptal et
    print("ADIM 1: MAT-RECO-2026-00096 (sayım fişi) iptal ediliyor...")
    reco = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00096")
    print(f"   Mevcut durum: docstatus={reco.docstatus}")
    print(f"   Items: {[(i.item_code, i.qty, i.warehouse) for i in reco.items]}")
    reco.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi (docstatus={reco.docstatus})")

    # ADIM 2: MAT-STE-2026-00276 (önceki ters kayıt) iptal et
    print("\nADIM 2: MAT-STE-2026-00276 (önceki ters kayıt) iptal ediliyor...")
    se276 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00276")
    se276.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 3: MAT-STE-2026-00150 iptal et
    print("\nADIM 3: MAT-STE-2026-00150 iptal ediliyor...")
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    se150.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # ADIM 4: Düzeltilmiş yeni fiş oluştur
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

    # ADIM 6: Sayımı yeniden yap (MAT-RECO-2026-00096 ile aynı mantıkta)
    print("\nADIM 6: Sayımı yeniden yapalım...")
    print("   (Sistem şu an 0 Kg görüyor olabilir, tekrar sayım gerekli)")
