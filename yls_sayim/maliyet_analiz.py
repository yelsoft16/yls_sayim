import frappe


def execute():
    print("=== MALİYET ANALİZİ (450 Kg YMV 0002) ===\n")

    # 00279 ters kayıt
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print("00279 (ters kayıt) bilgisi:")
    for r in d.items:
        print(f"  {r.item_code} | {r.qty} | {r.t_warehouse} | batch={r.batch_no} | basic_rate={r.basic_rate}")
    print(f"  00279 toplam tutar: {d.total_incoming_value} TL\n")

    # MMD 0022 mevcut durum
    print("MMD 0022 (mamul) - 289 ADET mevcut (Sevkiyat)")
    print("BOM: YMV 0002 yok. Hammadde olarak AMB kodları var.\n")

    print("=== SEÇENEKLERİN MALİYET ETKİSİ ===\n")

    print("--- Seçenek 1: 00279 iptal + MMD 0022 yeni fiş ---")
    print("  - 00279 iptal: YMV 0002 stoğu sıfırlanır")
    print("  - MMD 0022 yeni fiş: 450 Kg hammadde olarak kullanılır")
    print("  - MALİYET: YMV 0002 maliyeti MMD 0022'ye yansır")
    print("  - SORUN: YMV 0002 basic_rate=0 → 450 Kg × 0 = 0 TL maliyet")
    print("  - Sonuç: MMD 0022 maliyeti düşük görünür (hatalı)\n")

    print("--- Seçenek 2: 00279 kalsın + MMD 0022 yeni fiş (YMV 0002 hammadde olarak) ---")
    print("  - 00279 onaylı: YMV 0002 +450 Kg stoğa girdi")
    print("  - MMD 0022 yeni fiş: YMV 0002 (450 Kg, Sevkiyat) hammadde")
    print("  - MALİYET: YMV 0002 basic_rate=0 → MMD 0022 maliyeti 0 artar")
    print("  - SORUN: Yine sıfır maliyet (hatalı)\n")

    print("--- Seçenek 3: Stok sayımı ile düşür ---")
    print("  - 00279 iptal edilemez çünkü batch negatife düşer")
    print("  - Stock Reconciliation (sayım) ile YMV 0002 450 Kg → 0 Kg yapılır")
    print("  - MALİYET: Sayım farkı expense'a yazılır")
    print("  - SORUN: 450 Kg fire olarak görünür, MMD 0022'ye yansımaz")
    print("  - Sonuç: Açıklayıcı bir nedenle fire olarak yazılabilir\n")

    print("=== ÖNERİ ===")
    print("Maliyet doğruluğu için iki seçenek mantıklı:")
    print("  1) YMV 0002'ye gerçek birim maliyet girip Seçenek 1 veya 2 yapın")
    print("  2) Seçenek 3 ile fire olarak çıkarın")
    print("")
    print("Eğer 450 Kg YMV 0002 fiziksel olarak ELDEN ÇIKTI ise (satıldı/verildi):")
    print("  → Seçenek 3 en doğrusu (fire olarak)")
    print("Eğer ELDE ise ve MMD 0022 üretimine girecekse:")
    print("  → Seçenek 1 veya 2 (ama birim maliyet gerekli)")
