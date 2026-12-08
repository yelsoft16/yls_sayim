import frappe


def execute():
    eski = "AMB 0002"
    yeni = "AMB 0087"
    yeni_ad = frappe.db.get_value("Item", yeni, "item_name")
    
    # MME 0001 icin tum is emirlerini bul
    wo_list = frappe.get_all("Work Order",
        filters={"production_item": "MME 0001"},
        fields=["name", "status", "qty", "docstatus"],
        order_by="creation desc")
    
    print(f"MME 0001 is emirleri: {len(wo_list)} adet\n")
    
    duzeltilen = 0
    for wo_meta in wo_list:
        wo = frappe.get_doc("Work Order", wo_meta.name)
        durum = wo.status
        
        # AMB 0002 var mi?
        for item in wo.required_items:
            if item.item_code == eski:
                if wo.docstatus == 0:  # Taslak
                    # direct change
                    frappe.db.sql("""
                        UPDATE `tabWork Order Item`
                        SET item_code = %(yeni)s, item_name = %(yeni_ad)s
                        WHERE parent = %(wo)s AND item_code = %(eski)s
                    """, {"yeni": yeni, "yeni_ad": yeni_ad, "wo": wo.name, "eski": eski})
                    print(f"  ✅ {wo.name} ({durum}): {eski} → {yeni}")
                    duzeltilen += 1
                elif wo.docstatus == 1:  # Onayli
                    print(f"  ⚠️ {wo.name} ({durum}): Onayli, degistirilemez")
                elif wo.docstatus == 2:  # Iptal
                    print(f"  ℹ️ {wo.name} ({durum}): Iptal, atlandi")
                break
    
    frappe.db.commit()
    
    # Dogrula
    print(f"\n✅ {duzeltilen} is emri guncellendi.")
    
    # Tum MME 0001 WO'lari goster
    print(f"\n📋 Guncel MME 0001 Is Emirleri:")
    for wo_meta in wo_list:
        wo = frappe.get_doc("Work Order", wo_meta.name)
        amb_item = "YOK"
        for item in wo.required_items:
            if item.item_code in [eski, yeni]:
                amb_item = f"{item.item_code}"
        print(f"  {wo.name} | {wo.status} | qty={wo.qty} | Kova: {amb_item}")
