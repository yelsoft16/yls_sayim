import frappe


def execute():
    """Server Script: Sifir degerlemeye otomatik izin ver"""
    
    script_code = """# Sifir degerleme oranina sahip tum kalemlerde allow_zero_valuation_rate otomatik isaretle
for item in doc.items:
    rate = item.get("basic_rate") or item.get("rate") or 0
    if rate == 0:
        item.allow_zero_valuation_rate = 1"""
    
    dokumanlar = [
        "Stock Entry",
        "Purchase Receipt",
        "Purchase Invoice", 
        "Delivery Note",
        "Sales Invoice",
    ]
    
    for dt in dokumanlar:
        sn = f"auto_zero_val_{dt.lower().replace(' ', '_')}"
        
        if frappe.db.exists("Server Script", sn):
            doc = frappe.get_doc("Server Script", sn)
            doc.script = script_code
            doc.enabled = 1
            doc.save()
            print(f"✅ {dt}: Guncellendi")
        else:
            doc = frappe.get_doc({
                "doctype": "Server Script",
                "name": sn,
                "script_type": "DocType Event",
                "reference_doctype": dt,
                "doctype_event": "Before Save",
                "script": script_code,
                "enabled": 1
            })
            doc.insert()
            print(f"✅ {dt}: Olusturuldu ({sn})")
        
        frappe.db.commit()
    
    print("\n✅ Tum Server Script'ler aktif.")
    print("Artik degerleme orani 0 olan her kalem otomatik olarak sifir degerlemeye izinli olacak.")
