import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== GENEL KALINTI TARAMASI: 'YRD 0037' ==")
    checks = [
        ("Item", "name"), ("Item", "item_name"), ("Batch", "name"), ("Batch", "batch_id"),
        ("Batch", "item"), ("Serial and Batch Entry", "batch_no"), ("Serial and Batch Entry", "item_code"),
        ("Serial and Batch Bundle", "item_code"),
        ("Stock Ledger Entry", "batch_no"), ("Stock Ledger Entry", "item_code"),
        ("Stock Reconciliation Item", "batch_no"), ("Stock Reconciliation Item", "item_code"),
        ("Stock Entry Detail", "item_code"), ("Stock Entry Detail", "batch_no"),
        ("Delivery Note Item", "batch_no"), ("Delivery Note Item", "item_code"),
        ("Sales Invoice Item", "batch_no"), ("Sales Invoice Item", "item_code"),
        ("Purchase Receipt Item", "batch_no"), ("Purchase Receipt Item", "item_code"),
        ("Pick List Item", "batch_no"), ("Item Price", "batch_no"), ("Quality Inspection", "batch_no"),
        ("BOM Item", "item_code"), ("Packing Slip Item", "batch_no"), ("Packed Item", "batch_no"),
    ]
    for dt, col in checks:
        try:
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{dt}` WHERE {col} LIKE %s", "%YRD 0037%")[0][0]
            if n:
                print(f"  KALINTI| {dt}.{col} = {n}")
        except Exception as e:
            print(f"  ERR| {dt}.{col}", repr(e)[:60])
    print("  (yukarida satir yoksa kalinti yok)")

    print()
    print("== YRD 0026 GÜNCEL DURUM ==")
    print("ITEM|", frappe.db.get_value("Item", "YRD 0026",
        ["item_name", "has_batch_no", "disabled", "stock_uom"], as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("BATCHES|", frappe.db.sql(
        "SELECT name, batch_id, batch_qty, expiry_date FROM `tabBatch` WHERE item='YRD 0026'", as_dict=True))
    print("SLE_CNT|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026' AND is_cancelled=0")[0][0])
    print("BOM_USE|", frappe.db.sql(
        "SELECT parent, qty FROM `tabBOM Item` WHERE item_code='YRD 0026' ORDER BY parent", as_dict=True))

    print()
    print("== DEPO STOK RAPORU KONTROLÜ (Sevkiyat deposu MMŞ 0008 vs) ==")
    # kullanıcının göreceği yer: stok raporu item bazlı
    from erpnext.stock.utils import get_stock_balance
    print("YRD0026_BAL|", get_stock_balance("YRD 0026", "Yardımcı Malzeme - FURISAN",
          posting_date="2026-09-30", with_valuation_rate=True))