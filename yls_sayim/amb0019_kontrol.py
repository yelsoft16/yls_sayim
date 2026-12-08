import frappe


def execute():
    item_code = "AMB 0019"
    if not frappe.db.exists("Item", item_code):
        print(f"HATA: {item_code} bulunamadi")
        return

    item = frappe.get_doc("Item", item_code)
    print(f"Item: {item.name} - {item.item_name}")
    print(f"Has Batch No: {getattr(item, 'has_batch_no', None)}")
    print(f"Has Serial No: {getattr(item, 'has_serial_no', None)}")
    print(f"Batch Number Series: {getattr(item, 'batch_number_series', None)}")
    print(f"Default Warehouse: {getattr(item, 'default_warehouse', None)}")
    print(f"Is Stock Item: {getattr(item, 'is_stock_item', None)}")
    print("Item Defaults:")
    for d in getattr(item, 'item_defaults', []) or []:
        print(f"  Şirket: {getattr(d, 'company', None)} | Depo: {getattr(d, 'default_warehouse', None)}")
    
    print("\nSon stok hareketleri:")
    rows = frappe.get_all(
        "Stock Ledger Entry",
        filters={"item_code": item_code, "is_cancelled": 0},
        fields=["posting_date", "voucher_type", "voucher_no", "actual_qty", "warehouse", "batch_no"],
        order_by="posting_date desc, creation desc",
        page_length=10,
    )
    for r in rows:
        print(f"{r.posting_date} | {r.voucher_type} | {r.voucher_no} | {r.actual_qty:+.2f} | {r.warehouse} | batch={r.batch_no or 'YOK'}")
