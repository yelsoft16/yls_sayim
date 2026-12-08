import frappe


def execute():
    today = frappe.utils.today()
    print(f"=== Bugüne kadar (yıl başından {today} dahil) vişne konserve üretimleri ===\n")

    # vişne konserve kabul edilebilecek ürünler
    visne_items = frappe.get_all("Item",
        filters={"item_name": ["like", "%VİŞNE%KONSERVE%"]},
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc")

    print("Vişne konserve ürünleri:")
    for v in visne_items:
        print(f"  {v.name} | {v.item_name}")
    print()

    if not visne_items:
        print("Vişne konserve ürünü bulunamadı.")
        return

    rows = frappe.get_all("Stock Ledger Entry",
        filters={
            "item_code": ["in", [v.name for v in visne_items]],
            "voucher_type": "Stock Entry",
            "actual_qty": [">", 0],
            "is_cancelled": 0,
            "posting_date": ["between", ["2026-01-01", today]]
        },
        fields=["posting_date", "voucher_no", "item_code", "actual_qty"],
        order_by="posting_date asc, creation asc")

    toplam = 0
    print(f"{'Tarih':<12} {'Stok Fişi':<26} {'Ürün':<14} {'Miktar':>10}")
    print("-" * 65)
    for r in rows:
        toplam += r.actual_qty
        print(f"{str(r.posting_date):<12} {r.voucher_no:<26} {r.item_code:<14} {r.actual_qty:>10.0f}")

    print("-" * 65)
    print(f"Toplam vişne konserve üretimi: {toplam:,.0f} adet")
    print(f"İşlem sayısı: {len(rows)}")
