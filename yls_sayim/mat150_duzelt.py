import frappe


def execute():
    fis_no = "MAT-STE-2026-00150"
    print(f"=== {fis_no} düzeltme planı ===\n")

    se = frappe.get_doc("Stock Entry", fis_no)
    print(f"Belge durumu: docstatus={se.docstatus}")
    print(f"Tip: {se.stock_entry_type}")
    print(f"Work Order: {se.work_order}")
    print()

    if se.docstatus != 1:
        print("Belge onaylı değil. Düzeltme yapılamaz.")
        return

    # Mevcut yan ürün satırları
    mevcut = {}
    for row in se.items:
        if row.item_code in ("MMV 0002", "MMV 0003", "YMV 0002"):
            mevcut[row.item_code] = {
                "qty": row.qty,
                "row_name": row.name,
                "item_name": row.item_name,
            }

    print("Mevcut yan ürün satırları:")
    for kod, v in mevcut.items():
        print(f"  {kod}: {v['qty']} {('row=' + v['row_name'])}")
    print()

    # Düzeltme planı
    # 1. Belge iptal et (cancel)
    # 2. Amend oluştur
    # 3. Yeni belgeye düzeltilmiş miktarları yaz
    print("Düzeltme planı:")
    print("  1) Belge İPTAL edilecek (Cancel)")
    print("  2) Yeni taslak oluşturulacak (Amend)")
    print("  3) Yan ürün miktarları düzeltilecek:")
    print(f"     - MMV 0003 (VİŞNE SUYU): {mevcut.get('MMV 0003', {}).get('qty', '?')} → 161")
    print(f"     - MMV 0002 (VİŞNE PÜRE) : {mevcut.get('MMV 0002', {}).get('qty', '?')} → 189")
    print(f"     - YMV 0002 (2. BOY VİŞNE): değişmeyecek (450 Kg)")

    # 1. İptal
    print("\n1) Belge iptal ediliyor...")
    se.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi. Yeni durum: {se.docstatus}")

    # 2. Amend
    print("\n2) Amend oluşturuluyor...")
    se.reload()
    amended = frappe.copy_doc(se)
    amended.docstatus = 0
    amended.amended_from = fis_no

    # 3. Miktar düzeltmesi
    for row in amended.items:
        if row.item_code == "MMV 0003":
            row.qty = 161
            print(f"   MMV 0003 → 161 ADET")
        elif row.item_code == "MMV 0002":
            row.qty = 189
            print(f"   MMV 0002 → 189 ADET")

    amended.save(ignore_permissions=True)
    print(f"\n   ✓ Yeni taslak oluşturuldu: {amended.name}")

    # 4. Submit
    print("\n3) Yeni fiş onaylanıyor...")
    amended.submit()
    frappe.db.commit()
    print(f"   ✓ Onaylandı. Yeni docstatus: {amended.docstatus}")
    print(f"\n=== ÖZET ===")
    print(f"Eski fiş (iptal) : {fis_no} (docstatus=2)")
    print(f"Yeni fiş (onaylı): {amended.name} (docstatus=1)")
    print(f"  Düzeltme: MMV 0003 {mevcut.get('MMV 0003', {}).get('qty', '?')} → 161")
    print(f"            MMV 0002 {mevcut.get('MMV 0002', {}).get('qty', '?')} → 189")
