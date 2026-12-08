import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum


def execute():
    item_code = "YHM 0004"
    
    item = frappe.get_doc("Item", item_code)
    print("=" * 80)
    print(f"  {item_code} - {item.item_name} | Birim: {item.stock_uom}")
    print("=" * 80)
    
    # 1. Bin bakiyesi
    print("\n📦 GUNCEL STOK (Bin):")
    bins = frappe.get_all("Bin", filters={"item_code": item_code},
        fields=["warehouse", "actual_qty", "stock_value"])
    
    for b in bins:
        durum = "❌ EKSI" if b.actual_qty < 0 else "✅"
        print(f"  {durum} {b.warehouse}: {b.actual_qty:>10.2f} | Deger: {b.stock_value:>10.2f}")
    
    if not bins:
        print("  Bin kaydi yok!")
    
    # 2. Son hareketler
    print("\n📋 SON 10 HAREKET:")
    h = frappe.get_all("Stock Ledger Entry",
        filters={"item_code": item_code, "is_cancelled": 0},
        fields=["posting_date", "voucher_type", "voucher_no", 
                "actual_qty", "qty_after_transaction", "warehouse"],
        order_by="posting_date desc, creation desc", page_length=10)
    
    for x in h:
        yon = "+" if x.actual_qty > 0 else ""
        wh = x.warehouse.replace(" - FURISAN", "")
        print(f"  {x.posting_date} | {x.voucher_no:<25} | {yon}{x.actual_qty:>8.2f} → {x.qty_after_transaction:>8.2f} | {wh}")
    
    # 3. Son 7 gun ozet
    print("\n📊 SON 7 GUN OZET:")
    baslangic = frappe.utils.add_days(frappe.utils.today(), -7)
    son = frappe.get_all("Stock Ledger Entry",
        filters={"item_code": item_code, "posting_date": [">=", baslangic], "is_cancelled": 0},
        fields=["actual_qty", "warehouse"])
    
    giris = sum(x.actual_qty for x in son if x.actual_qty > 0)
    cikis = sum(abs(x.actual_qty) for x in son if x.actual_qty < 0)
    print(f"  Giriş: {giris:.2f} | Çıkış: {cikis:.2f} | Net: {giris - cikis:.2f}")
