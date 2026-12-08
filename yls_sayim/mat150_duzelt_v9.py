import frappe


def execute():
    print("=== Düzeltilmiş fiş oluşturuluyor (Final) ===\n")

    # ADIM 1: YMV 0002 batch 2026/189 stoğa geri koy (önceki ters kayıt iptal edilmişti)
    print("ADIM 1: YMV 0002 batch 2026/189 stoğa geri (450 Kg)...")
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

    # ADIM 2: Düzeltilmiş yeni fiş oluştur (00150'yi kopyala)
    print("\nADIM 2: Düzeltilmiş yeni fiş oluşturuluyor...")
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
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

    # ADIM 3: Onayla
    print("\nADIM 3: Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı (docstatus=1)")

    # ADIM 4: Ters kayıt (reversal) iptal et
    print("\nADIM 4: Ters kayıt (reversal) iptal ediliyor...")
    reversal.reload()
    reversal.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    print(f"\n=== ÖZET ===")
    print(f"Eski fiş (iptal)      : MAT-STE-2026-00150")
    print(f"Yeni düzeltilmiş fiş  : {amended.name} (onaylı)")
    print(f"  - MMV 0003 (VİŞNE SUYU)  → 161 ADET (önceki 288,06)")
    print(f"  - MMV 0002 (VİŞNE PÜRE) → 189 ADET (önceki 288,06)")
    print(f"  - YMV 0002 (2. BOY VİŞNE) → 450 Kg (değişmedi)")

    # Son durum
    print(f"\n=== Mevcut Stok ===\n")
    for ic in ["MMV 0002", "MMV 0003", "YMV 0002"]:
        bins = frappe.get_all("Bin", filters={"item_code": ic}, fields=["warehouse", "actual_qty"])
        for b in bins:
            if b.actual_qty:
                wh = (b.warehouse or '').replace(' - FURISAN', '')
                print(f"  {ic} | {wh} | {b.actual_qty:,.2f}")
