import frappe


def execute():
    item_code = "YMM 0007"
    fisler = ["MAT-STE-2026-00062", "MAT-STE-2026-00063", "MAT-STE-2026-00112"]
    
    for fno in fisler:
        if not frappe.db.exists("Stock Entry", fno):
            print(f"{fno}: Bulunamadi")
            continue
        
        ste = frappe.get_doc("Stock Entry", fno)
        durum = {0: "Taslak", 1: "Onayli", 2: "Iptal"}.get(ste.docstatus, "?")
        
        print(f"\n{'='*70}")
        print(f"  {ste.name} | Tip: {ste.stock_entry_type} | {durum}")
        print(f"  Is Emri: {ste.work_order or 'YOK'} | Tarih: {ste.posting_date}")
        print(f"{'='*70}")
        
        for item in ste.items:
            if item.item_code == item_code:
                print(f"  {item.item_code} | s_wh: {item.s_warehouse or '-':<30} | "
                      f"t_wh: {item.t_warehouse or '-':<30} | qty: {item.qty}")
                print(f"  → Bu bir {'GIRIS' if item.t_warehouse and not item.s_warehouse else 'CIKIS' if item.s_warehouse and not item.t_warehouse else 'TRANSFER (depodan depoya)'}")
