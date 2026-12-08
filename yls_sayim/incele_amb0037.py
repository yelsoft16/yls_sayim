import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum


def execute():
    """AMB 0037 - TENEKE KUTU 5/1 (TUTTİ FURUTTİLİK) stok durumu"""
    item_code = "AMB 0037"
    
    # Ürün bilgisi
    item = frappe.get_doc("Item", item_code)
    print("=" * 90)
    print(f"  ÜRÜN: {item_code} - {item.item_name}")
    print(f"  Birim: {item.stock_uom}")
    print("=" * 90)
    
    # Bin bakiyesi (gerçek anlık stok)
    bin_data = frappe.get_all("Bin",
        filters={"item_code": item_code},
        fields=["warehouse", "actual_qty", "stock_value", "valuation_rate"])
    
    print("\n📦 Bin (Anlık Stok) Bakiyeleri:")
    for b in bin_data:
        durum = "✅" if b['actual_qty'] >= 0 else "❌ EKSİ"
        print(f"  {durum} {b['warehouse']}: {b['actual_qty']:>12.2f} | Değer: {b['stock_value']:>12.2f}")
    
    # Fiş bazında hareket özeti
    print("\n📋 Fiş Bazında Hareket Özeti:")
    print(f"{'Tarih':<12} {'Fiş Tipi':<25} {'Fiş No':<28} {'Durum':<8} {'Miktar':>10}  SonrakiBakiye")
    print("-" * 105)
    
    from collections import defaultdict
    
    hareketler = frappe.get_all("Stock Ledger Entry",
        filters={"item_code": item_code, "is_cancelled": 0},
        fields=["posting_date", "voucher_type", "voucher_no", "actual_qty", 
                "qty_after_transaction", "warehouse"],
        order_by="posting_date asc, creation asc")
    
    for h in hareketler:
        after = h['qty_after_transaction']
        print(f"{str(h['posting_date']):<12} {h['voucher_type']:<25} {h['voucher_no']:<28} "
              f"{'Onaylı':<8} {h['actual_qty']:>10.2f}  → {after:>12.2f}  ({h['warehouse']})")
    
    # Alış irsaliyesi var mı?
    print("\n📥 Alış İrsaliyeleri:")
    pr_items = frappe.get_all("Purchase Receipt Item",
        filters={"item_code": item_code, "docstatus": 1},
        fields=["parent", "qty", "rate", "warehouse"])
    if pr_items:
        for p in pr_items:
            print(f"  {p['parent']}: {p['qty']} birim, Depo: {p['warehouse']}")
    else:
        print("  ❌ HİÇ ALIŞ İRSALİYESİ YOK!")
    
    # Aynı zamanda AMB 0075'in Bin bakiyesini de kontrol edelim
    print("\n" + "=" * 90)
    print("  AMB 0075 - Bin Bakiyesi (Doğrulama)")
    print("=" * 90)
    bin_0075 = frappe.get_all("Bin",
        filters={"item_code": "AMB 0075"},
        fields=["warehouse", "actual_qty", "stock_value"])
    for b in bin_0075:
        durum = "✅" if b['actual_qty'] >= 0 else "❌ EKSİ"
        print(f"  {durum} {b['warehouse']}: {b['actual_qty']:>12.2f} | Değer: {b['stock_value']:>12.2f}")
