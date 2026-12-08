import frappe


def execute():
    """MFG-WO-2026-00033 icin yeni miktarlarla amend olustur"""
    
    try:
        # Orijinal is emrini amend et (yeni draft versiyon)
        old_wo = frappe.get_doc("Work Order", "MFG-WO-2026-00033")
        
        # Amend - yeni draft olustur
        new_wo = frappe.copy_doc(old_wo)
        new_wo.amended_from = old_wo.name
        new_wo.status = "Draft"
        new_wo.docstatus = 0
        new_wo.produced_qty = 0
        
        # Yeni miktarlar (Ayse Hanim'in istedigi)
        # Elma: 1670 kg, Şeker: 700 kg, Fruktoz: 350 kg
        # BOM'a gore qty basina: Elma=4.0, Seker=1.57, Fruktoz=0.85
        # Urun miktarini 448 olarak koruyup, malzeme miktarlarini guncelle
        
        for item in new_wo.required_items:
            if item.item_code == "HME 0003":  # ELMA
                item.required_qty = 1670.0
            elif item.item_code == "YHM 0001":  # SEKER
                item.required_qty = 700.0
            elif item.item_code == "YHM 0004":  # FRUKTOZ
                item.required_qty = 350.0
        
        new_wo.insert()
        frappe.db.commit()
        
        print(f"✅ Yeni is emri olusturuldu: {new_wo.name}")
        print(f"   Urun: {new_wo.production_item} - "
              f"{frappe.db.get_value('Item', new_wo.production_item, 'item_name')}")
        print(f"   Uretim Miktari: {new_wo.qty}")
        print(f"   Durum: Taslak")
        print(f"   Amended From: {new_wo.amended_from}")
        print(f"\n📋 Guncellenen Malzeme Miktarlari:")
        
        for item in new_wo.required_items:
            isaret = ""
            if item.item_code in ["HME 0003", "YHM 0001", "YHM 0004"]:
                isaret = " ✨ DEGISTI"
                # Eski miktari bul
                old_qty = 0
                for oi in old_wo.required_items:
                    if oi.item_code == item.item_code:
                        old_qty = oi.required_qty
                        break
                degisim = f"(Eski: {old_qty:.2f})"
            else:
                degisim = ""
            
            item_name = frappe.db.get_value("Item", item.item_code, "item_name")
            print(f"   {item.item_code} - {item_name}: {item.required_qty:.2f} {degisim}{isaret}")
        
    except Exception as e:
        print(f"HATA: {e}")
        import traceback
        traceback.print_exc()
