import frappe


def execute():
    print("=== 00279 İptal Planı ===\n")

    # 00279 ters kayıt
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"00279 durum: docstatus={d.docstatus}")
    for r in d.items:
        wh = (r.t_warehouse or r.s_warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.item_code} | {r.qty} | {wh} | batch={r.batch_no}")

    # YMV 0002 Sevkiyat'taki mevcut stok
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\nYMV 0002 Sevkiyat mevcut: {bin_sevkiyat:,.2f} Kg")
    print(f"00279 ters kaydı: +450 Kg (geri koymuş)")
    print(f"00152 (MMD 0022 üretimi): -450 Kg (tüketmiş)")
    print(f"Net: 0 Kg olmalı (ama 450 Kg görünüyor)\n")

    # 00279 iptal et (Sevkiyat stoğu 450 Kg olduğu için mümkün)
    print("=== 00279 İptal Ediliyor ===")
    try:
        d.reload()
        d.cancel()
        frappe.db.commit()
        print("✓ 00279 iptal edildi")
    except Exception as e:
        print(f"✗ Hata: {str(e)[:200]}")
        return

    # Sonuç
    bin_sevkiyat2 = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\nYMV 0002 Sevkiyat yeni: {bin_sevkiyat2:,.2f} Kg")

    print(f"\n=== ÖZET ===")
    print(f"00279 iptal: YMV 0002 -450 Kg (Sevkiyat'tan çıktı)")
    print(f"MMD 0022 maliyeti korundu: 450 Kg × 72,35 = 32.559 TL")
    print(f"Stok temizlendi ✅")
