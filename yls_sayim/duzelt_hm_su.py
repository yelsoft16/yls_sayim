import frappe


def execute():
    """HM SU eksi stoğunu Malzeme Transferi ile düzelt"""
    
    # 1. Önceki başarısız sayım fişini iptal et
    try:
        reco = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00040")
        if reco.docstatus == 1:
            reco.cancel()
            print("✅ MAT-RECO-2026-00040 iptal edildi.")
    except Exception as e:
        print(f"İptal hatası (önemsiz): {e}")
    
    # 2. Malzeme Transferi (Stock Entry - Material Transfer) oluştur
    # Hammadde'den Yardımcı Malzeme'ye 312.64 birim SU aktar
    # Bu, üretimde yanlış depodan çekilen SU'yu doğru depoya taşır
    
    doc = frappe.get_doc({
        "doctype": "Stock Entry",
        "stock_entry_type": "Material Transfer",
        "purpose": "Material Transfer",
        "posting_date": "2026-06-16",
        "posting_time": "10:30:00",
        "company": "Furisan Gıda Sanayi",
        "items": [
            {
                "item_code": "HM SU",
                "s_warehouse": "Hammadde - FURISAN",       # Kaynak: Hammadde
                "t_warehouse": "Yardımcı Malzeme - FURISAN",  # Hedef: Yardımcı Malzeme
                "qty": 312.64,
                "transfer_qty": 312.64,
                "conversion_factor": 1.0,
                "uom": "Kg",
                "stock_uom": "Kg"
            }
        ]
    })
    
    doc.insert()
    print(f"✅ Transfer fişi oluşturuldu: {doc.name}")
    
    doc.submit()
    print(f"✅ Transfer fişi onaylandı: {doc.name}")
    
    # 3. Sonuçları kontrol et
    from frappe.query_builder import DocType
    from frappe.query_builder.functions import Sum
    
    SLE = DocType("Stock Ledger Entry")
    r = (frappe.qb.from_(SLE)
        .select(SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where((SLE.item_code == "HM SU") & (SLE.is_cancelled == 0))
        .groupby(SLE.warehouse)
        .run(as_dict=True))
    
    print("\n=== HM SU Güncel Bakiyeler ===")
    for x in r:
        durum = "✅" if x["bakiye"] >= 0 else "⚠️"
        print(f"  {durum} {x['warehouse']}: {x['bakiye']:>12.2f}")
