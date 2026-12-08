import frappe


def execute():
    item_code = "YMM 0007"
    tarih = "2026-06-19"
    
    h = frappe.get_all("Stock Ledger Entry",
        filters={
            "item_code": item_code,
            "posting_date": tarih,
            "is_cancelled": 0
        },
        fields=["voucher_type", "voucher_no", "actual_qty",
                "warehouse", "qty_after_transaction"],
        order_by="creation asc")
    
    if not h:
        print(f"19 Haziran'da hic hareket yok.")
        return
    
    print(f"=== {item_code} - 19 Haziran 2026 ===\n")
    
    for x in h:
        yon = "GIRIS" if x.actual_qty > 0 else "CIKIS"
        print(f"  {yon} | {x.voucher_no} | {x.actual_qty:+.0f} bidon | {x.warehouse}")
        if x.voucher_type == "Stock Entry":
            wo = frappe.db.get_value("Stock Entry", x.voucher_no, "work_order")
            if wo:
                urun = frappe.db.get_value("Work Order", wo, "production_item")
                urun_adi = frappe.db.get_value("Item", urun, "item_name")
                print(f"         → {wo} ({urun_adi})")
    
    cikis = sum(abs(x.actual_qty) for x in h if x.actual_qty < 0)
    giris = sum(x.actual_qty for x in h if x.actual_qty > 0)
    print(f"\n  GIRIS: {giris:.0f} | CIKIS: {cikis:.0f} bidon")
