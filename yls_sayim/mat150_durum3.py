import frappe


def execute():
    print("=== Tüm MAT-STE-2026-00150* ve geri kalanları göster ===\n")
    for fn in ["MAT-STE-2026-00150", "MAT-STE-2026-00150-1", "MAT-STE-2026-00275", "MAT-STE-2026-00276", "MAT-STE-2026-00277", "MAT-STE-2026-00278", "MAT-STE-2026-00279"]:
        try:
            d = frappe.get_doc("Stock Entry", fn)
            print(f"  {fn}: docstatus={d.docstatus}")
        except Exception as e:
            print(f"  {fn}: {e}")

    print("\n=== MMV 0001-1 batch bilgisi ===")
    item = frappe.get_doc("Item", "MMV 0001-1")
    print(f"  has_batch_no: {getattr(item, 'has_batch_no', None)}")
    print(f"  has_serial_no: {getattr(item, 'has_serial_no', None)}")

    # Eski MAT-STE-2026-00150'nin orijinal bundle'ı neydi
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    print("\n=== MAT-STE-2026-00150 item detayı ===")
    for r in se150.items:
        print(f"  {r.item_code:<14} qty={r.qty} batch={r.batch_no} bundle={r.serial_and_batch_bundle}")

    # YMV 0002 mevcut stok
    print("\n=== YMV 0002 Mevcut Stok ===")
    bins = frappe.get_all("Bin", filters={"item_code": "YMV 0002"}, fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f} Kg")

    # MMV 0001-1 mevcut stok
    print("\n=== MMV 0001-1 Mevcut Stok ===")
    bins = frappe.get_all("Bin", filters={"item_code": "MMV 0001-1"}, fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f}")
