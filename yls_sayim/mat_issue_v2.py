import frappe


def execute():
    print("=== Material Issue (v2 - Bundle oluşturacak) ===\n")

    acc = frappe.db.get_value("Account", {"account_number": "710.01.0001"}, "name")

    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat: {bin_sevkiyat:,.2f} Kg")

    # Material Issue (batch_no çıkar, bundle'ı oluştursun)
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
    })

    mi.save(ignore_permissions=True)
    print(f"  Taslak: {mi.name}")

    # Bundle atandı mı?
    bundle = mi.items[0].serial_and_batch_bundle
    print(f"  Bundle: {bundle}")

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
    print(f"Mal değer: 32.559,07 TL (üretim maliyetinde)")
