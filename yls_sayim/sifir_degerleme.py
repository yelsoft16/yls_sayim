import frappe


def execute():
    """Tum child tablolara allow_zero_valuation_rate ekle ve kontrol et"""
    
    hedef_tablolar = [
        "Stock Entry Detail",
        "Purchase Receipt Item", 
        "Purchase Invoice Item",
        "Delivery Note Item",
        "Sales Invoice Item",
    ]
    
    for dt in hedef_tablolar:
        meta = frappe.get_meta(dt)
        has_it = meta.has_field("allow_zero_valuation_rate")
        
        if has_it:
            print(f"✅ {dt}: alan zaten var")
        else:
            print(f"❌ {dt}: alan YOK, ekleniyor...")
            try:
                frappe.get_doc({
                    "doctype": "Custom Field",
                    "dt": dt,
                    "fieldname": "allow_zero_valuation_rate",
                    "fieldtype": "Check",
                    "label": "Sifir Degerlemeye Izin Ver",
                    "insert_after": "rate" if "rate" in [f.fieldname for f in meta.fields] else "qty",
                    "description": "Bu satir icin sifir degerleme oraniyla islem yapilabilir",
                    "translatable": 0
                }).insert()
                frappe.db.commit()
                print(f"  ✅ Eklendi!")
            except Exception as e:
                print(f"  ⚠️ Hata: {e}")
    
    print("\n✅ Tum tablolar kontrol edildi.")
