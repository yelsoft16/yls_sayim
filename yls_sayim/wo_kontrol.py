import frappe


def execute():
    wo_name = "MFG-WO-2026-00048"
    
    if not frappe.db.exists("Work Order", wo_name):
        print(f"{wo_name} bulunamadi!")
        # Benzer isim ara
        benzer = frappe.get_all("Work Order",
            filters={"name": ["like", "MFG-WO-2026-00048%"]},
            fields=["name", "status", "production_item"])
        for b in benzer:
            print(f"  {b.name} | {b.status}")
        return
    
    wo = frappe.get_doc("Work Order", wo_name)
    item_name = frappe.db.get_value("Item", wo.production_item, "item_name")
    
    print(f"Is Emri: {wo.name} | Durum: {wo.status}")
    print(f"Urun: {wo.production_item} - {item_name}")
    print(f"Miktar: {wo.qty} | Source WH: {wo.source_warehouse}")
    print(f"\nGerekli Malzemeler:")
    print(f"{'Kalem':<20} {'Miktar':>10} {'Kaynak Depo':<30} {'Mevcut Stok':>12} {'Yeterli?':>10}")
    print("-" * 90)
    
    for item in wo.required_items:
        # Kaynak depodaki mevcut stok
        wh = item.source_warehouse or wo.source_warehouse
        mevcut = frappe.db.get_value("Bin",
            {"item_code": item.item_code, "warehouse": wh}, "actual_qty") or 0
        
        yeter = "✅" if mevcut >= item.required_qty else "❌ EKSI"
        
        item_name_short = frappe.db.get_value("Item", item.item_code, "item_name") or "?"
        if len(item_name_short) > 18:
            item_name_short = item_name_short[:16] + ".."
        
        print(f"{item.item_code} {item_name_short:<14} {item.required_qty:>10.2f} "
              f"{wh:<30} {mevcut:>12.2f} {yeter:>10}")
    
    print()
