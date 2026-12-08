import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum


def execute():
    SLE = DocType("Stock Ledger Entry")
    
    # HM SU tüm depo bakiyeleri
    r = (frappe.qb.from_(SLE)
        .select(SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where((SLE.item_code == "HM SU") & (SLE.is_cancelled == 0))
        .groupby(SLE.warehouse)
        .run(as_dict=True))
    
    print("=== SLE'ye göre HM SU bakiyeleri ===")
    for x in r:
        print(f"  {x['warehouse']}: {x['bakiye']}")
    
    b = frappe.db.get_value("Bin", 
        {"item_code": "HM SU", "warehouse": "Yardımcı Malzeme - FURISAN"}, 
        "actual_qty")
    print(f"\nBin (Yardımcı Malzeme): {b}")
    
    # Son Stock Reconciliation'ı kontrol et
    reco = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00040")
    print(f"\nFiş: {reco.name}, Durum: {'Onaylı' if reco.docstatus==1 else 'Taslak' if reco.docstatus==0 else 'İptal'}")
    for item in reco.items:
        print(f"  Ürün: {item.item_code}, Depo: {item.warehouse}, qty: {item.qty}, current_qty: {getattr(item, 'current_qty', 'N/A')}")
    
    # Bu reco'nun SLE kayıtları
    sle_entries = frappe.get_all("Stock Ledger Entry", 
        filters={"voucher_type": "Stock Reconciliation", "voucher_no": "MAT-RECO-2026-00040"},
        fields=["item_code", "warehouse", "actual_qty", "qty_after_transaction"])
    print(f"\nSLE kayıtları ({len(sle_entries)} adet):")
    for s in sle_entries:
        print(f"  {s['item_code']} | {s['warehouse']} | actual_qty={s['actual_qty']} | after={s['qty_after_transaction']}")
