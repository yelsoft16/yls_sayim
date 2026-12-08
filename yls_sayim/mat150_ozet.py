import frappe


def execute():
    print("=== MEVCUT DURUM (Değişiklik özeti) ===\n")

    # 1. 00150 durumu
    try:
        d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
        print(f"MAT-STE-2026-00150: docstatus={d.docstatus} ({'İPTAL' if d.docstatus == 2 else 'ONAYLI' if d.docstatus == 1 else 'TASLAK'})")
    except Exception as e:
        print(f"MAT-STE-2026-00150: bulunamadı ({e})")

    # 2. Tüm test/işlem fişleri
    for fn in ["MAT-STE-2026-00275", "MAT-STE-2026-00276", "MAT-STE-2026-00277", "MAT-STE-2026-00278", "MAT-STE-2026-00279"]:
        try:
            d = frappe.get_doc("Stock Entry", fn)
            print(f"{fn}: docstatus={d.docstatus} ({'İPTAL' if d.docstatus == 2 else 'ONAYLI' if d.docstatus == 1 else 'TASLAK'})")
        except Exception as e:
            print(f"{fn}: bulunamadı")

    # 3. Sayım fişleri
    for fn in ["MAT-RECO-2026-00094", "MAT-RECO-2026-00096", "MAT-RECO-2026-00097"]:
        try:
            d = frappe.get_doc("Stock Reconciliation", fn)
            print(f"{fn}: docstatus={d.docstatus} ({'İPTAL' if d.docstatus == 2 else 'ONAYLI' if d.docstatus == 1 else 'TASLAK'})")
        except Exception as e:
            print(f"{fn}: bulunamadı")

    # 4. Stok durumu
    print("\n=== MEVCUT STOK ===")
    for ic in ["MMV 0001-1", "MMV 0002", "MMV 0003", "YMV 0002"]:
        bins = frappe.get_all("Bin", filters={"item_code": ic}, fields=["warehouse", "actual_qty"])
        for b in bins:
            if b.actual_qty:
                wh = (b.warehouse or '').replace(' - FURISAN', '')
                print(f"  {ic} | {wh} | {b.actual_qty:,.2f}")
