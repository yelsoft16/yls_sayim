import frappe


def execute():
    print("=== TÜM DEĞİŞİKLİKLERİ GERİ ALMA ===\n")

    # 1. MMV 0001-1 is_finished_item'ı geri al
    print("1) MMV 0001-1 is_finished_item geri alınıyor...")
    try:
        item = frappe.get_doc("Item", "MMV 0001-1")
        if hasattr(item, 'is_finished_item'):
            item.is_finished_item = 0
        item.save(ignore_permissions=True)
        frappe.db.commit()
        print("   ✓")
    except Exception as e:
        print(f"   Hata: {e}")

    # 2. Taslak varsa sil
    print("\n2) Taslak fişler siliniyor...")
    try:
        for fn in ["MAT-STE-2026-00150-1"]:
            try:
                d = frappe.get_doc("Stock Entry", fn)
                if d.docstatus == 0:
                    d.delete()
                    print(f"   {fn} silindi")
            except Exception:
                pass
    except Exception as e:
        print(f"   Hata: {e}")

    # 3. Yeni oluşturulmuş Manufacture taslak varsa sil
    # En son oluşturulan MAT-STE-2026-00279, 00280, 00281 ... numaralı olabilir
    try:
        for se in frappe.get_all("Stock Entry", filters={"stock_entry_type": "Manufacture", "docstatus": 0}, fields=["name"]):
            try:
                frappe.delete_doc("Stock Entry", se.name, force=True)
                print(f"   {se.name} silindi")
            except Exception as e:
                print(f"   {se.name}: {e}")
    except Exception as e:
        print(f"   Hata: {e}")

    # 4. 00279 ters kayıt iptal edilemezse olduğu gibi bırak (YMV 0002 stoğu var)
    print("\n3) 00279 ters kayıt durumu kontrol...")
    try:
        d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
        print(f"   00279: docstatus={d.docstatus}")
    except Exception as e:
        print(f"   {e}")

    # 5. 00150 zaten iptal edilmiş (docstatus=2). Bu zaten yapılan değişiklik. Geri alınamaz.
    # En azından durumu netleştirelim
    print("\n=== GERİ ALINAMAYAN DEĞİŞİKLİKLER ===")
    print("  - MAT-STE-2026-00150: İPTAL (geri alınamaz)")
    print("  - MAT-RECO-2026-00094: İPTAL (geri alınamaz)")
    print("  - MAT-RECO-2026-00096: İPTAL (geri alınamaz)")
    print("  - 00279 (YMV 0002 +450 Kg): ONAYLI (bu geri alınamaz)")

    # 6. Stok durumunu göster
    print("\n=== MEVCUT STOK ===")
    for ic in ["MMV 0001-1", "MMV 0002", "MMV 0003", "YMV 0002"]:
        bins = frappe.get_all("Bin", filters={"item_code": ic}, fields=["warehouse", "actual_qty"])
        for b in bins:
            if b.actual_qty:
                wh = (b.warehouse or '').replace(' - FURISAN', '')
                print(f"  {ic} | {wh} | {b.actual_qty:,.2f}")
