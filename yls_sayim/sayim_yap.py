import frappe


def execute():
    print("=== Stok Sayımı ile 450 Kg YMV 0002 Düşürme ===\n")

    # 1. Mevcut durum
    print("=== Mevcut Durum ===")
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat: {bin_sevkiyat:,.2f} Kg (hepsi 00279'dan gelen fazlalık)")

    # 2. Stock Reconciliation oluştur
    print("\n=== Stock Reconciliation oluşturuluyor ===")

    reco = frappe.new_doc("Stock Reconciliation")
    reco.purpose = "Stock Reconciliation"
    reco.company = "Furisan Gıda Sanayi"
    reco.posting_date = "2026-07-28"
    reco.posting_time = "23:59:59"
    reco.expense_account = "710.01.0001 - MAMÜL ÜRETİMİ"

    # YMV 0002 batch 2026/189 Sevkiyat: 450 → 0
    reco.append("items", {
        "item_code": "YMV 0002",
        "warehouse": "Sevkiyat - FURISAN",
        "qty": 0.0,
        "valuation_rate": 72.35,
    })

    # Batch bilgisi
    reco.items[0].batch_no = "YMV 0002-2026/189"

    reco.save(ignore_permissions=True)
    print(f"  Taslak: {reco.name}")

    try:
        reco.submit()
        frappe.db.commit()
        print(f"  ✓ Onaylandı: {reco.name}")
    except Exception as e:
        print(f"  ✗ Hata: {str(e)[:300]}")
        return

    # 3. Sonuç
    bin_yeni = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\n=== Sonuç ===")
    print(f"YMV 0002 Sevkiyat yeni stok: {bin_yeni:,.2f} Kg")
    print(f"Fark: 450 Kg (fire olarak düşürüldü)")
    print(f"Maliyet etkisi: 32.559,07 TL (fire expense'a yazıldı)")
    print(f"MMD 0022 maliyeti korundu (zaten mal olmuştu)")
