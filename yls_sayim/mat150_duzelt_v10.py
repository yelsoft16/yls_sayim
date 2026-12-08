import frappe


def execute():
    print("=== Taslak durumu ve batch atama ===\n")

    try:
        amended = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150-1")
        print(f"Taslak durum: docstatus={amended.docstatus}")
        print(f"İçerik ({len(amended.items)} satır):")
        for r in amended.items:
            bundle = r.serial_and_batch_bundle or "YOK"
            batch = r.batch_no or "YOK"
            print(f"  {r.item_code:<14} {r.qty:>10,.2f} {r.stock_uom or '':<6} batch={batch} bundle={bundle}")
    except Exception as e:
        print(f"Taslak bulunamadı: {e}")
        return

    # YMV 0002 / YMV 001-1 / YMV 0003 / MMV 0001-1 / MMV 0002 batch gerekli mi kontrol et
    for r in amended.items:
        if not r.batch_no and not r.serial_and_batch_bundle:
            item_doc = frappe.get_doc("Item", r.item_code)
            has_batch = getattr(item_doc, "has_batch_no", 0)
            print(f"  {r.item_code}: has_batch_no={has_batch}")

    # Mevcut durum: MAT-STE-2026-00150 orijinalde batch yoktu
    # Çözüm: 00279 iptal et, amended'i sil, manuel düzeltme yap
    print("\n=== 00279 ve 00150-1'i temizle ===\n")
    se279 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"00279 iptal: docstatus={se279.docstatus}")
    se279.cancel()
    frappe.db.commit()
    print(f"   ✓ İptal edildi")

    # Taslağı sil
    print("\n00150-1 taslak siliniyor...")
    amended.delete()
    frappe.db.commit()
    print(f"   ✓ Silindi")
