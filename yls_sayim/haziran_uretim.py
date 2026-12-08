import frappe


def execute():
    # 1. Haziran uretim raporu
    urunler = ["MML 0006", "MME 0013"]
    print("=" * 80)
    print("  HAZİRAN 2026 ÜRETİM RAPORU")
    print("=" * 80)
    
    for urun in urunler:
        item_name = frappe.db.get_value("Item", urun, "item_name")
        
        giris = frappe.get_all("Stock Ledger Entry",
            filters={
                "item_code": urun,
                "posting_date": ["between", ["2026-06-01", "2026-06-30"]],
                "actual_qty": [">", 0],
                "is_cancelled": 0,
                "voucher_type": "Stock Entry"
            },
            fields=["posting_date", "voucher_no", "actual_qty", "warehouse"],
            order_by="posting_date asc")
        
        toplam = sum(x.actual_qty for x in giris)
        
        print(f"\n📦 {urun} - {item_name}")
        print(f"   Toplam: {toplam:.0f} Adet ({len(giris)} üretim)\n")
        print(f"   {'Tarih':<12} {'Stok Fişi':<28} {'Miktar':>8}")
        print(f"   {'-'*50}")
        for x in giris:
            print(f"   {str(x.posting_date):<12} {x.voucher_no:<28} {x.actual_qty:>8.0f}")
        print(f"   {'TOPLAM':>40} {toplam:>8.0f}")
    
    # 2. Bugun uretim
    today = frappe.utils.today()
    print(f"\n\n{'='*80}")
    print(f"  BUGÜN ÜRETİMİ ({today})")
    print(f"{'='*80}")
    
    bugun = frappe.get_all("Stock Ledger Entry",
        filters={
            "posting_date": today,
            "actual_qty": [">", 0],
            "is_cancelled": 0,
            "voucher_type": "Stock Entry"
        },
        fields=["item_code", "voucher_no", "actual_qty", "warehouse"],
        order_by="creation asc")
    
    if not bugun:
        print("\n  Bugün üretim yapılmamış.")
    else:
        print(f"\n  {'Ürün Kodu':<15} {'Ürün Adı':<35} {'Miktar':>8} {'Stok Fişi'}")
        print(f"  {'-'*75}")
        for x in bugun:
            item_name = frappe.db.get_value("Item", x.item_code, "item_name") or "?"
            if len(item_name) > 33:
                item_name = item_name[:31] + ".."
            print(f"  {x.item_code:<15} {item_name:<35} {x.actual_qty:>8.0f} {x.voucher_no}")
