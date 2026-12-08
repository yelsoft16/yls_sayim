import frappe


def execute():
    print("=== Baskısız 5/1 Teneke Kutu - VİŞNE KONSERVE Stok ===\n")

    # 1. Teneke kutu ürünlerini listele
    items = frappe.get_all("Item",
        filters={"item_name": ["like", "%TENEKE KUTU 5/1%"]},
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc")

    print("Teneke kutu 5/1 ürünleri:")
    for i in items:
        print(f"  {i.name} | {i.item_name} | {i.stock_uom}")
    print()

    # 2. BASKISIZ olanı filtrele
    baskisiz = [i for i in items if "BASKISIZ" in (i.item_name or "").upper() or "BASKI" not in (i.item_name or "").upper()]
    if not baskisiz:
        # hepsini görelim
        print("Baskısız olarak işaretlenmiş ürün yok. Tüm teneke kutuları gösteriyorum:")
        for i in items:
            print(f"  - {i.name} | {i.item_name}")
    else:
        print(f"\nBaskısız teneke kutu (potansiyel eşleşme):")
        for i in baskisiz:
            print(f"  {i.name} | {i.item_name}")

    # 3. Tüm teneke kutuların stok durumu
    print("\n=== Tüm TENEKE KUTU ürünlerinin stoğu ===\n")
    print(f"{'Kod':<14} {'Ürün Adı':<50} {'Depo':<28} {'Miktar':>12} {'Birim'}")
    print("-" * 120)

    toplam_baskisiz = 0
    toplam_baskili = 0
    for item in items:
        bins = frappe.get_all("Bin",
            filters={"item_code": item.name, "actual_qty": ["!=", 0]},
            fields=["warehouse", "actual_qty"])
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"{item.name:<14} {(item.item_name or '')[:49]:<50} {wh:<28} {b.actual_qty:>12,.2f} {item.stock_uom or ''}")
            if "BASKISIZ" in (item.item_name or "").upper() or "BASKI" not in (item.item_name or "").upper():
                toplam_baskisiz += b.actual_qty
            else:
                toplam_baskili += b.actual_qty

    print(f"\n=== ÖZET ===\n")
    print(f"Baskısız teneke kutu stoku: {toplam_baskisiz:,.2f} ADET")
    print(f"Baskılı teneke kutu stoku  : {toplam_baskili:,.2f} ADET")
