import frappe


def execute():
    """MAT-RECO-2026-00008-1 fişini detaylı inceler"""
    
    # Bu isimde Stock Reconciliation var mı?
    name = "MAT-RECO-2026-00008-1"
    exists = frappe.db.exists("Stock Reconciliation", name)
    print(f"Fiş mevcut mu: {exists}")
    
    if not exists:
        # Belki -1 olmadan dene
        name2 = "MAT-RECO-2026-00008"
        exists2 = frappe.db.exists("Stock Reconciliation", name2)
        print(f"MAT-RECO-2026-00008 mevcut mu: {exists2}")
        if exists2:
            name = name2
    
    if not exists and not exists2:
        print("Fiş bulunamadı!")
        return
    
    doc = frappe.get_doc("Stock Reconciliation", name)
    print(f"\nFiş: {doc.name}")
    print(f"Durum: {doc.docstatus} (0=Taslak, 1=Onaylı, 2=İptal)")
    print(f"Tarih: {doc.posting_date}")
    print(f"Amaç: {doc.purpose}")
    print(f"Şirket: {doc.company}")
    print(f"\nKalem sayısı: {len(doc.items)}")
    
    for i, item in enumerate(doc.items):
        print(f"\n  Kalem {i+1}:")
        print(f"    Ürün: {item.item_code}")
        print(f"    Depo: {item.warehouse}")
        print(f"    qty (sayılan): {item.qty}")
        print(f"    current_qty: {getattr(item, 'current_qty', 'YOK')}")
        print(f"    current_valuation_rate: {getattr(item, 'current_valuation_rate', 'YOK')}")
        print(f"    valuation_rate: {item.valuation_rate}")
        print(f"    amount: {getattr(item, 'amount', 'YOK')}")
        print(f"    current_amount: {getattr(item, 'current_amount', 'YOK')}")
    
    # SLE'de bu fişin kayıtları
    sle = frappe.get_all("Stock Ledger Entry",
        filters={"voucher_type": "Stock Reconciliation", "voucher_no": name},
        fields=["item_code", "warehouse", "actual_qty", "qty_after_transaction", 
                "stock_value", "valuation_rate", "stock_value_difference"])
    
    print(f"\nSLE Kayıtları ({len(sle)} adet):")
    for s in sle:
        print(f"  {s['item_code']} | {s['warehouse']} | actual_qty={s['actual_qty']} | "
              f"after={s['qty_after_transaction']} | val_diff={s['stock_value_difference']}")
    
    # Tüm SLE'de AMB 0075 için başlangıç durumu
    print("\n=== AMB 0075 SLE Kronolojisi ===")
    all_sle = frappe.get_all("Stock Ledger Entry",
        filters={"item_code": "AMB 0075", "is_cancelled": 0},
        fields=["posting_date", "voucher_type", "voucher_no", "actual_qty", 
                "qty_after_transaction", "valuation_rate", "stock_value"],
        order_by="posting_date asc, creation asc")
    
    for s in all_sle:
        print(f"  {s['posting_date']} | {s['voucher_type']:<20} {s['voucher_no']:<25} | "
              f"qty={s['actual_qty']:>10.2f} | after={s['qty_after_transaction']:>10.2f} | "
              f"rate={s['valuation_rate']:>8.2f} | val={s['stock_value']:>12.2f}")
