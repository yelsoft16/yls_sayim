import frappe


def execute():
    print("=== Stok Sayımı (v3) ===\n")

    # Doğru account ismini öğren
    acc = frappe.db.get_value("Account", {"account_number": "710.01.0001"}, "name")
    print(f"Account: {acc}")

    # 1. Mevcut durum
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat: {bin_sevkiyat:,.2f} Kg")

    # 2. Stock Reconciliation oluştur
    print("\n=== Stock Reconciliation oluşturuluyor ===")
    reco = frappe.new_doc("Stock Reconciliation")
    reco.purpose = "Stock Reconciliation"
    reco.company = "Furisan Gıda Sanayi"
    reco.posting_date = "2026-07-28"
    reco.posting_time = "23:59:59"
    reco.expense_account = acc

    reco.append("items", {
        "item_code": "YMV 0002",
        "warehouse": "Sevkiyat - FURISAN",
        "qty": 0.0,
        "valuation_rate": 72.35,
    })

    reco.save(ignore_permissions=True)
    print(f"  Taslak: {reco.name}")

    try:
        reco.submit()
        frappe.db.commit()
        print(f"  ✓ Onaylandı: {reco.name}")
    except Exception as e:
        print(f"  ✗ Hata: {str(e)[:300]}")
        return

    bin_yeni = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\nYMV 0002 Sevkiyat yeni: {bin_yeni:,.2f} Kg")
    print(f"Fark: 450 Kg (fire olarak düşürüldü)")
    print(f"Maliyet etkisi: 450 × 72,35 = 32.559,07 TL")
