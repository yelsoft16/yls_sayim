import frappe


def execute():
    """İlk raporda eksi görünen tüm ürünlerin Bin bakiyelerini kontrol et"""
    
    eski_eksi_kalemler = [
        ("MMA 0001", "Sevkiyat - FURISAN"),
        ("AMB 0075", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0037", "Yardımcı Malzeme - FURISAN"),
        ("HM SU", "Hammadde - FURISAN"),
        ("HM SU", "Yardımcı Malzeme - FURISAN"),
        ("MMV 0001", "Sevkiyat - FURISAN"),
        ("AMB 0093", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0078", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0017", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0089", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0119", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0005", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0002", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0114", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0105", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0091", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0001", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0018", "Yardımcı Malzeme - FURISAN"),
        ("AMB 0081", "Yardımcı Malzeme - FURISAN"),
    ]
    
    print(f"{'Ürün Kodu':<15} {'Depo':<35} {'Bin actual_qty':>14} {'Bin stock_value':>14} {'SLE SUM(actual_qty)':>18}")
    print("-" * 100)
    
    from frappe.query_builder import DocType
    from frappe.query_builder.functions import Sum
    SLE = DocType("Stock Ledger Entry")
    
    for item_code, warehouse in eski_eksi_kalemler:
        # Bin bakiyesi
        bin_qty = frappe.db.get_value("Bin",
            {"item_code": item_code, "warehouse": warehouse}, "actual_qty")
        bin_val = frappe.db.get_value("Bin",
            {"item_code": item_code, "warehouse": warehouse}, "stock_value")
        
        # SLE toplamı
        sle_sum = (frappe.qb.from_(SLE)
            .select(Sum(SLE.actual_qty))
            .where((SLE.item_code == item_code) & 
                   (SLE.warehouse == warehouse) & 
                   (SLE.is_cancelled == 0))
            .run())[0][0] or 0
        
        durum = "✅" if (bin_qty is None or bin_qty >= 0) else "❌"
        print(f"{durum} {item_code:<13} {warehouse:<35} {bin_qty:>14.2f} {bin_val or 0:>14.2f} {sle_sum:>18.2f}")
    
    # Ayrıca Bin'de hiç kaydı olmayanları da göster
    print("\n\nBin'de KAYDI OLMAYAN (ama SLE'de olan) veya farklı durumlar:")
    for item_code, warehouse in eski_eksi_kalemler:
        bin_exists = frappe.db.exists("Bin", {"item_code": item_code, "warehouse": warehouse})
        sle_count = frappe.db.count("Stock Ledger Entry", 
            {"item_code": item_code, "warehouse": warehouse, "is_cancelled": 0})
        
        if not bin_exists and sle_count > 0:
            print(f"  ⚠️ {item_code} @ {warehouse}: SLE'de {sle_count} hareket var ama Bin kaydı YOK!")
