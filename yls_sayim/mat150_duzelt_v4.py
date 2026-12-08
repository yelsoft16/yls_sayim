import frappe


def execute():
    print("=== Basit Düzeltme Yöntemi ===\n")

    # 1. Ters kayıt (MAT-STE-2026-00275) iptal et
    se275 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00275")
    print(f"1) MAT-STE-2026-00275 iptal ediliyor (docstatus={se275.docstatus})...")
    se275.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi (docstatus=2)")

    # 2. MAT-STE-2026-00150'yi iptal et
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    print(f"\n2) MAT-STE-2026-00150 iptal ediliyor (docstatus={se150.docstatus})...")
    se150.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi (docstatus=2)")

    # 3. Düzeltilmiş yeni fiş oluştur
    print("\n3) Düzeltilmiş yeni fiş oluşturuluyor (Amend)...")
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

    # 4. Onayla
    print("\n4) Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı (docstatus=1)")

    print(f"\n=== ÖZET ===")
    print(f"Eski fiş (iptal)      : MAT-STE-2026-00150")
    print(f"Geçici ters kayıt     : MAT-STE-2026-00275 (iptal edildi)")
    print(f"Yeni düzeltilmiş fiş  : {amended.name} (onaylı)")
    print(f"  - MMV 0003 (VİŞNE SUYU)  → 161 ADET (önceki 288,06)")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET (önceki 288,06)")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (değişmedi)")
    print(f"")
    print(f"NOT: MAT-RECO-2026-00096 (17 Temmuz sayımı 189) ile uyumlu ✅")
