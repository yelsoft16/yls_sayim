import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum
from datetime import datetime


def execute():
    """HM SU'nun Yardımcı Malzeme deposundaki hareketlerini inceler"""
    SLE = DocType("Stock Ledger Entry")
    
    # Yardımcı Malzeme deposundaki HM SU hareketleri
    print("=" * 100)
    print("  HM SU - Yardımcı Malzeme Deposu Stok Hareketleri")
    print("=" * 100)
    
    hareketler = frappe.get_all(
        "Stock Ledger Entry",
        filters={
            "item_code": "HM SU",
            "warehouse": ["like", "%Yardımcı Malzeme%"],
            "is_cancelled": 0
        },
        fields=["posting_date", "posting_time", "voucher_type", "voucher_no",
                "actual_qty", "qty_after_transaction", "stock_value", "company"],
        order_by="posting_date asc, posting_time asc"
    )
    
    if not hareketler:
        print("\nBu depoda HM SU için hiç hareket bulunamadı.")
        return
    
    print(f"Toplam {len(hareketler)} hareket bulundu:\n")
    print(f"{'Tarih':<12} {'Saat':<10} {'Fiş Tipi':<22} {'Fiş No':<25} {'Miktar':>10} {'Sonraki Stok':>14} {'Değer':>14}")
    print("-" * 100)
    
    for h in hareketler:
        print(f"{str(h.posting_date):<12} {str(h.posting_time).split('.')[0]:<10} "
              f"{h.voucher_type:<22} {h.voucher_no:<25} {h.actual_qty:>10.3f} "
              f"{h.qty_after_transaction:>14.3f} {h.stock_value or 0:>14.2f}")
    
    # HM SU'nun tüm depolardaki genel durumu
    print("\n" + "=" * 100)
    print("  HM SU - Tüm Depolardaki Durum")
    print("=" * 100)
    
    tum = (
        frappe.qb.from_(SLE)
        .select(SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where((SLE.item_code == "HM SU") & (SLE.is_cancelled == 0))
        .groupby(SLE.warehouse)
        .run(as_dict=True)
    )
    
    for t in tum:
        print(f"  {t['warehouse']:<50} Bakiye: {t['bakiye']:>12.3f}")
    
    # Ayrıca HM SU'nun hangi üretim fişlerinde hammadde olarak değil de 
    # yardımcı malzeme deposundan çekildiğini bulalım
    print("\n" + "=" * 100)
    print("  HM SU - Yardımcı Malzeme Deposunu Kullanan Fişler (Tekil)")
    print("=" * 100)
    
    # Extract unique vouchers
    seen = set()
    for h in hareketler:
        key = (h.voucher_type, h.voucher_no)
        if key not in seen:
            seen.add(key)
            docstatus = frappe.db.get_value(h.voucher_type, h.voucher_no, "docstatus")
            print(f"  {h.voucher_type:<25} {h.voucher_no:<25} Durum: {'Taslak' if docstatus==0 else 'Onaylı' if docstatus==1 else 'İptal'}")
