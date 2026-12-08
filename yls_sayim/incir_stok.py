import frappe


def execute():
    # 1. İncir içeren ürünleri bul
    items = frappe.get_all("Item",
        filters={"item_name": ["like", "%İNCİR%"]},
        fields=["item_code", "item_name", "stock_uom"])
    
    print("=== İNCİR İÇEREN ÜRÜNLER ===\n")
    for item in items:
        print(f"  {item.item_code} | {item.item_name} | {item.stock_uom}")
    
    # 2. Hammadde olanları filtrele (HME veya H kodlu olanlar)
    print("\n=== İNCİR Hammadde Stokları ===\n")
    
    for item in items:
        # Hammadde grubunda mı kontrol et
        item_doc = frappe.get_doc("Item", item.item_code)
        
        # Bin bakiyesi
        bins = frappe.get_all("Bin",
            filters={"item_code": item.item_code},
            fields=["warehouse", "actual_qty"])
        
        if bins:
            toplam = sum(b.actual_qty for b in bins)
            print(f"  📦 {item.item_code} - {item.item_name}")
            for b in bins:
                if b.actual_qty != 0:
                    wh = b.warehouse.replace(" - FURISAN", "")
                    print(f"     {wh}: {b.actual_qty:,.2f} {item.stock_uom}")
            print(f"     TOPLAM: {toplam:,.2f} {item.stock_uom}\n")
