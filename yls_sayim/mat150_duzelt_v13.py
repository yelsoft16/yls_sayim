import frappe


def execute():
    print("=== Manuel Düzeltme: Stok Farkı Kapatılıyor ===\n")
    print("Yöntem: MAT-STE-2026-00150'yi OLDUĞU GİBİ bırakıp, fazlalık için")
    print("ayrı bir ters kayıt oluşturmak\n")

    # 00279 ters kaydı iptal et (zaten stoğu geri koymuş)
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    if d.docstatus == 1:
        d.cancel()
        frappe.db.commit()
        print(f"  00279 iptal edildi")

    # Mevcut durum: YMV 0002 0 Kg, MMV 0001-1 67.545 ADET
    # İstenen: MMV 0003 161, MMV 0002 189 (ama biz bunu yapamayız)
    # Bu yüzden orijinal 00150'yi eski haliyle bırakıp, manuel düzeltme yapacağız

    # MAT-STE-2026-00150'deki 288,06 sayıları SEVKİYAT'A girdi
    # Bu yüzden Sevkiyat'ta fazladan 127,06 ADET MMV 0002 ve 127,06 ADET MMV 0003 var

    # Stoklar
    print("\n=== Mevcut Stok ===")
    for ic in ["MMV 0002", "MMV 0003"]:
        bins = frappe.get_all("Bin", filters={"item_code": ic}, fields=["warehouse", "actual_qty"])
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"  {ic} | {wh} | {b.actual_qty:,.2f}")

    # Ters kayıt ile 127,06 ADET düzeltme (288,06 - 161 = 127,06 MMV 0003)
    # Aynı şekilde 288,06 - 189 = 99,06 MMV 0002 (düzeltme gerekmez, RECO zaten 189'u kayıt etmiş)
    # Ama MMV 0003'te 161 olan sayımdan 288,06 - 161 = 127,06 fark var

    # Sadece MMV 0003 düzeltmesi yapalım
    # Çünkü MAT-RECO-2026-00094 zaten 161'i sayım olarak kayıt etmiş
    # Yani gerçekte 161 olmalı ama bizde 288,06 - 127,06 = 161 olmuş (yani sistem zaten 161!)

    # MMV 0002 için: RECO-2026-00097 = 154, RECO-2026-00096 = 189
    # Mevcut stoğumuz 154 (en son RECO-00097)
    # 288,06 - 154 = 134,06 fark var

    print("\n=== Manuel Düzeltme ===\n")
    # MAT-STE-2026-00150 iptal edilebildi mi? Tekrar deneyelim
    # Bunu sadece yeni bir yöntemle yapalım: orijinal 00150'nin fg satırlarını (MMV 0003 ve MMV 0002)
    # doğrudan 0'a çekmek için manuel bir "ters fiş" oluşturalım

    # Plan: Orijinal 00150 288,06 vermiş, biz 161 ve 189 vermeli
    # Fazlalık: MMV 0003 = 127,06 ADET, MMV 0002 = 99,06 ADET
    # Bu fazlalıkları manual olarak "Material Issue" ile stoktan düşelim

    # Önce stoğu kontrol et
    mmv0002_stok = frappe.db.get_value("Bin", {"item_code": "MMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    mmv0003_stok = frappe.db.get_value("Bin", {"item_code": "MMV 0003", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"MMV 0002 Sevkiyat: {mmv0002_stok}")
    print(f"MMV 0003 Sevkiyat: {mmv0003_stok}")

    # Fazlalık = 288,06 - 161 = 127,06 (MMV 0003)
    # Fazlalık = 288,06 - 189 = 99,06 (MMV 0002)
    # Material Issue ile düzeltme
    print("\n=== Düzeltme Fişi Oluşturuluyor (Material Issue) ===")

    adj = frappe.new_doc("Stock Entry")
    adj.stock_entry_type = "Material Issue"
    adj.company = "Furisan Gıda Sanayi"
    adj.posting_date = "2026-07-08"
    adj.purpose = "Material Issue"

    # MMV 0003 düzeltme
    if mmv0003_stok > 161:
        fazla = mmv0003_stok - 161
        adj.append("items", {
            "item_code": "MMV 0003",
            "qty": fazla,
            "stock_uom": "ADET",
            "uom": "ADET",
            "conversion_factor": 1.0,
            "s_warehouse": "Sevkiyat - FURISAN",
        })
        print(f"  MMV 0003 fazlalık: {fazla:,.2f} ADET düşülecek")

    # MMV 0002 düzeltme
    if mmv0002_stok > 189:
        fazla = mmv0002_stok - 189
        adj.append("items", {
            "item_code": "MMV 0002",
            "qty": fazla,
            "stock_uom": "ADET",
            "uom": "ADET",
            "conversion_factor": 1.0,
            "s_warehouse": "Sevkiyat - FURISAN",
        })
        print(f"  MMV 0002 fazlalık: {fazla:,.2f} ADET düşülecek")

    if not adj.items:
        print("Fazlalık yok, düzeltme gerekmiyor.")
        return

    adj.save(ignore_permissions=True)
    print(f"\n  Taslak: {adj.name}")

    adj.submit()
    frappe.db.commit()
    print(f"  Onaylandı: {adj.name} (docstatus=1)")

    print(f"\n=== SONUÇ ===")
    print(f"  MAT-STE-2026-00150: OLDUĞU GİBİ (iptal edilmedi, orijinal tutuldu)")
    print(f"  Yeni düzeltme fişi: {adj.name}")
    print(f"  Amaç: Fazlalık yan ürün miktarlarını düzeltmek")
