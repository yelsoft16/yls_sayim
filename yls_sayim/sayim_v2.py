import frappe


def execute():
    print("=== Stok Sayımı (v2) ===\n")

    # 1. Mevcut durum
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat: {bin_sevkiyat:,.2f} Kg")

    # 2. Mevcut expense account'ları
    print("\n=== Hesap Planı ===")
    accounts = frappe.get_all("Account", filters={"account_number": ["like", "710%"]}, fields=["name", "account_number"], limit=20)
    for a in accounts:
        print(f"  {a.account_number} - {a.name}")

    # 3. Stock Reconciliation oluştur (doğru alanlarla)
    print("\n=== Stock Reconciliation oluşturuluyor ===")
    reco = frappe.new_doc("Stock Reconciliation")
    reco.purpose = "Stock Reconciliation"
    reco.company = "Furisan Gıda Sanayi"
    reco.posting_date = "2026-07-28"
    reco.posting_time = "23:59:59"

    # Difference account (sadece fire için expense account)
    reco.expense_account = "710.01.0001 - MAMÜL ÜRETİMİ - FURISAN"

    # YMV 0002 batch 2026/189 Sevkiyat: 450 → 0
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

    # 4. Sonuç
    bin_yeni = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\n=== Sonuç ===")
    print(f"YMV 0002 Sevkiyat yeni: {bin_yeni:,.2f} Kg")
