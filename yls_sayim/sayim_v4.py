import frappe


def execute():
    print("=== Stok Sayımı (v4 - Batch Bundle ile) ===\n")

    acc = frappe.db.get_value("Account", {"account_number": "710.01.0001"}, "name")

    # 1. Bundle oluştur
    print("1) Serial and Batch Bundle oluşturuluyor...")
    bundle = frappe.new_doc("Serial and Batch Bundle")
    bundle.item_code = "YMV 0002"
    bundle.warehouse = "Sevkiyat - FURISAN"
    bundle.type_of_transaction = "Outward"
    bundle.voucher_type = "Stock Reconciliation"
    bundle.company = "Furisan Gıda Sanayi"
    bundle.posting_date = "2026-07-28"

    bundle.append("entries", {
        "batch_no": "YMV 0002-2026/189",
        "qty": 450.0,
        "warehouse": "Sevkiyat - FURISAN",
    })

    bundle.save(ignore_permissions=True)
    print(f"   Taslak: {bundle.name}")

    try:
        bundle.submit()
        frappe.db.commit()
        print(f"   ✓ Onaylandı: {bundle.name}")
    except Exception as e:
        print(f"   ✗ Hata: {str(e)[:200]}")
        return

    # 2. Stock Reconciliation oluştur
    print("\n2) Stock Reconciliation oluşturuluyor...")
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
        "serial_and_batch_bundle": bundle.name,
    })

    reco.save(ignore_permissions=True)
    print(f"   Taslak: {reco.name}")

    try:
        reco.submit()
        frappe.db.commit()
        print(f"   ✓ Onaylandı: {reco.name}")
    except Exception as e:
        print(f"   ✗ Hata: {str(e)[:300]}")
        return

    bin_yeni = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\nYMV 0002 Sevkiyat yeni: {bin_yeni:,.2f} Kg")
