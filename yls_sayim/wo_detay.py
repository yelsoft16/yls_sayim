import frappe


def execute():
    wo_name = "MFG-WO-2026-00033"
    
    # Tum versiyonlari bul
    all_wo = frappe.get_all("Work Order",
        filters={"name": ["like", "MFG-WO-2026-00033%"]},
        fields=["name", "qty", "status", "production_item", "bom_no", "docstatus"],
        order_by="creation desc")
    
    print("=== MFG-WO-2026-00033 ve Varyantlari ===")
    for w in all_wo:
        durum = {0: "Taslak", 1: "Onayli", 2: "Iptal"}.get(w.docstatus, "?")
        item = frappe.db.get_value("Item", w.production_item, "item_name")
        print(f"  {w.name} | {item} | qty={w.qty} | {durum} | BOM={w.bom_no}")
    
    # BOM detayi
    print("\n=== BOM-MML 0006-002 Kalemleri ===")
    if frappe.db.exists("BOM", "BOM-MML 0006-002"):
        bom = frappe.get_doc("BOM", "BOM-MML 0006-002")
        for item in bom.items:
            item_name = frappe.db.get_value("Item", item.item_code, "item_name")
            print(f"  {item.item_code} - {item_name}: {item.qty} (fire: {getattr(item, 'scrap', 0)})")
    else:
        # Farkli BOM ara
        boms = frappe.get_all("BOM",
            filters={"item": "MML 0006"},
            fields=["name", "is_active", "is_default"])
        for b in boms:
            print(f"  BOM: {b.name} | Aktif: {b.is_active} | Varsayilan: {b.is_default}")
            bom = frappe.get_doc("BOM", b.name)
            for item in bom.items:
                item_name = frappe.db.get_value("Item", item.item_code, "item_name")
                print(f"    {item.item_code} - {item_name}: {item.qty}")
