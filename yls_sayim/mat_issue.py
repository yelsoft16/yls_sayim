import frappe


def execute():
    print("=== Material Issue ile 450 Kg düşürme ===\n")

    # Mevcut durum
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat: {bin_sevkiyat:,.2f} Kg")

    # Material Issue (stok çıkışı)
    print("\n=== Material Issue oluşturuluyor ===")
    mi = frappe.new_doc("Stock Entry")
    mi.stock_entry_type = "Material Issue"
    mi.company = "Furisan Gıda Sanayi"
    mi.posting_date = "2026-07-28"
    mi.posting_time = "23:59:59"

    mi.append("items", {
        "item_code": "YMV 0002",
        "qty": 450.0,
        "stock_uom": "Kg",
        "uom": "Kg",
        "conversion_factor": 1.0,
        "s_warehouse": "Sevkiyat - FURISAN",
        "batch_no": "YMV 0002-2026/189",
    })

    mi.save(ignore_permissions=True)
    print(f"  Taslak: {mi.name}")

    try:
        mi.submit()
        frappe.db.commit()
        print(f"  ✓ Onaylandı: {mi.name}")
    except Exception as e:
        print(f"  ✗ Hata: {str(e)[:300]}")
        return

    bin_yeni = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\n=== Sonuç ===")
    print(f"YMV 0002 Sevkiyat yeni: {bin_yeni:,.2f} Kg")
    print(f"Düşülen: 450 Kg (Material Issue)")
    print(f"Mal değer: 450 × 72,35 = 32.559,07 TL (üretimde kullanılmış)")
