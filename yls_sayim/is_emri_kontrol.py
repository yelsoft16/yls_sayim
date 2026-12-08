import frappe
import json


def execute():
    # 1. MAT-STE-2026-00077 neden iptal edildi?
    print("=" * 80)
    print("  MAT-STE-2026-00077 (IPTAL) Detay")
    print("=" * 80)
    
    try:
        ste = frappe.get_doc("Stock Entry", "MAT-STE-2026-00077")
        print(f"  Durum: {ste.docstatus} | Tip: {ste.stock_entry_type}")
        print(f"  Is Emri: {ste.work_order}")
        print(f"  Kalem sayisi: {len(ste.items)}")
        
        for i, item in enumerate(ste.items):
            print(f"  [{i+1}] {item.item_code} | s_wh: {item.s_warehouse} | "
                  f"t_wh: {item.t_warehouse} | qty: {item.qty} | "
                  f"rate: {getattr(item, 'basic_rate', 'N/A')}")
    except Exception as e:
        print(f"  HATA: {e}")
    
    # 2. MAT-STE-2026-00077-1 (Onayli)
    print("\n" + "=" * 80)
    print("  MAT-STE-2026-00077-1 (ONAYLI) Detay")
    print("=" * 80)
    
    try:
        ste2 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00077-1")
        print(f"  Durum: {ste2.docstatus} | Tip: {ste2.stock_entry_type}")
        print(f"  Is Emri: {ste2.work_order}")
        print(f"  Kalem sayisi: {len(ste2.items)}")
        
        for i, item in enumerate(ste2.items):
            print(f"  [{i+1}] {item.item_code} | s_wh: {item.s_warehouse} | "
                  f"t_wh: {item.t_warehouse} | qty: {item.qty} | "
                  f"rate: {getattr(item, 'basic_rate', 'N/A')}")
    except Exception as e:
        print(f"  HATA: {e}")
    
    # 3. En son 2 hata kaydini tam metinle goster
    print("\n" + "=" * 80)
    print("  SON HATA DETAYLARI")
    print("=" * 80)
    
    errors = frappe.get_all("Error Log",
        fields=["name", "error", "method", "creation"],
        order_by="creation desc", page_length=3)
    
    for e in errors:
        print(f"\n--- {e.name} | {e.creation} ---")
        print(f"  Method: {e.method}")
        error_text = e.error or ""
        # ilk 500 karakter
        print(f"  Hata: {error_text[:500]}")
    
    # 4. MFG-WO-2026-00033 durumu - neden Not Started?
    print("\n" + "=" * 80)
    print("  MFG-WO-2026-00033 (Not Started)")
    print("=" * 80)
    
    try:
        wo = frappe.get_doc("Work Order", "MFG-WO-2026-00033")
        print(f"  Urun: {wo.production_item} - {frappe.db.get_value('Item', wo.production_item, 'item_name')}")
        print(f"  Miktar: {wo.qty} | Durum: {wo.status}")
        print(f"  BOM: {wo.bom_no}")
        print(f"  Source WH: {wo.source_warehouse}")
        print(f"  FG WH: {wo.fg_warehouse}")
    except Exception as e:
        print(f"  HATA: {e}")
