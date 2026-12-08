import frappe


def execute():
    item_code = "MMV 0003"
    print(f"=== {item_code} - VİŞNE SUYU 5/1 Kg TNK | 2026 üretim detayı ===\n")

    # 1. Tüm üretim fişleri
    rows = frappe.get_all("Stock Ledger Entry",
        filters={
            "item_code": item_code,
            "voucher_type": "Stock Entry",
            "actual_qty": [">", 0],
            "is_cancelled": 0,
            "posting_date": ["between", ["2026-01-01", "2026-12-31"]]
        },
        fields=["posting_date", "voucher_no", "actual_qty", "warehouse", "batch_no"],
        order_by="posting_date asc, creation asc")

    toplam = 0
    print(f"{'Tarih':<12} {'Stok Fişi':<28} {'Miktar':>10} {'Birim':<6} {'Depo':<25} {'Parti'}")
    print("-" * 95)
    for r in rows:
        toplam += r.actual_qty
        depo = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"{str(r.posting_date):<12} {r.voucher_no:<28} {r.actual_qty:>10.2f} {'ADET':<6} {depo:<25} {r.batch_no or 'YOK'}")
    print(f"\nToplam: {toplam:,.2f}")

    # 2. Item UOM
    item = frappe.get_doc("Item", item_code)
    print(f"\nStok UOM: {item.stock_uom}")
