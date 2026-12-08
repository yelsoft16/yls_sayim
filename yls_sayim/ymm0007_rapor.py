import frappe


def execute():
    item_code = "YMM 0007"
    today = frappe.utils.today()
    
    h = frappe.get_all("Stock Ledger Entry",
        filters={
            "item_code": item_code,
            "posting_date": today,
            "is_cancelled": 0
        },
        fields=["voucher_type", "voucher_no", "actual_qty",
                "warehouse", "qty_after_transaction"],
        order_by="creation asc")
    
    print(f"=== {item_code} - {today} (Bugun) Hareketleri ===\n")
    
    for x in h:
        yon = "📥 GIRIS" if x.actual_qty > 0 else "📤 CIKIS"
        print(f"  {yon} | {x.voucher_type} | {x.voucher_no}")
        print(f"         Miktar: {x.actual_qty:+.2f} | Bakiye: {x.qty_after_transaction:.2f}")
        print(f"         Depo: {x.warehouse}")
        
        if x.voucher_type == "Stock Entry":
            ste = frappe.get_doc("Stock Entry", x.voucher_no)
            wo = ste.work_order
            if wo:
                urun = frappe.db.get_value("Work Order", wo, "production_item")
                urun_adi = frappe.db.get_value("Item", urun, "item_name")
                print(f"         Is Emri: {wo} → {urun_adi}")
        print()
    
    # Ozet
    cikis_toplam = sum(abs(x.actual_qty) for x in h if x.actual_qty < 0)
    giris_toplam = sum(x.actual_qty for x in h if x.actual_qty > 0)
    print(f"  Bugun GIRIS: {giris_toplam:.0f} bidon")
    print(f"  Bugun CIKIS: {cikis_toplam:.0f} bidon")
