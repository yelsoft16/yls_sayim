import frappe


def execute():
    print("=== VİŞNE SUYU Stok Giriş/Çıkış Analizi ===\n")
    today = frappe.utils.today()

    # Tüm vişne suyu ürünleri
    items = frappe.get_all("Item",
        filters={"item_name": ["like", "%VİŞNE SUYU%"], "is_stock_item": 1},
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc")

    print("Vişne suyu ürünleri:")
    for i in items:
        print(f"  {i.name} | {i.item_name} | {i.stock_uom}")
    print()

    if not items:
        print("Vişne suyu ürünü bulunamadı.")
        return

    # Her ürün için 2026 yılı giriş/çıkış analizi
    print("=== 2026 Yılı Stok Hareket Özeti ===\n")
    print(f"{'Kod':<14} {'Ürün Adı':<35} {'Giriş':>12} {'Çıkış':>12} {'Net':>12} {'Birim'}")
    print("-" * 100)

    toplam_giris = 0
    toplam_cikis = 0
    for item in items:
        # Giriş (actual_qty > 0)
        giris = frappe.db.sql("""
            SELECT IFNULL(SUM(actual_qty), 0) AS toplam, COUNT(*) AS sayi
            FROM `tabStock Ledger Entry`
            WHERE item_code = %s
              AND actual_qty > 0
              AND is_cancelled = 0
              AND posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        """, (item.name,), as_dict=True)[0]

        # Çıkış (actual_qty < 0)
        cikis = frappe.db.sql("""
            SELECT IFNULL(SUM(actual_qty), 0) AS toplam, COUNT(*) AS sayi
            FROM `tabStock Ledger Entry`
            WHERE item_code = %s
              AND actual_qty < 0
              AND is_cancelled = 0
              AND posting_date BETWEEN '2026-01-01' AND '2026-12-31'
        """, (item.name,), as_dict=True)[0]

        net = giris.toplam + cikis.toplam
        toplam_giris += giris.toplam
        toplam_cikis += cikis.toplam
        print(f"{item.name:<14} {(item.item_name or '')[:34]:<35} {giris.toplam:>12.2f} {cikis.toplam:>12.2f} {net:>12.2f} {item.stock_uom or ''}")

    print("-" * 100)
    print(f"{'TOPLAM':<14} {'':<35} {toplam_giris:>12.2f} {toplam_cikis:>12.2f} {toplam_giris+toplam_cikis:>12.2f}")

    # Mevcut stok durumu
    print("\n=== Mevcut Stok ===\n")
    print(f"{'Kod':<14} {'Ürün Adı':<35} {'Depo':<25} {'Miktar':>12} {'Birim'}")
    print("-" * 100)
    for item in items:
        bins = frappe.get_all("Bin",
            filters={"item_code": item.name, "actual_qty": ["!=", 0]},
            fields=["warehouse", "actual_qty"])
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"{item.name:<14} {(item.item_name or '')[:34]:<35} {wh:<25} {b.actual_qty:>12.2f} {item.stock_uom or ''}")
