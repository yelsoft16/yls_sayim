import frappe


def execute():
    """Bin tablosu üzerinden GERÇEK negatif stok raporu"""
    
    # Bin'de actual_qty < 0 olan tüm kalemler
    negatifler = frappe.get_all("Bin",
        filters={"actual_qty": ["<", 0]},
        fields=["item_code", "warehouse", "actual_qty", "stock_value"],
        order_by="actual_qty asc")
    
    if not negatifler:
        print("✅ Negatif stoğa düşen hiçbir ürün yok!")
        return
    
    # Ürün isimlerini al
    item_codes = list(set(r["item_code"] for r in negatifler))
    item_map = {}
    for it in frappe.get_all("Item", filters={"item_code": ["in", item_codes]},
                              fields=["item_code", "item_name", "stock_uom"]):
        item_map[it.item_code] = it
    
    # Depo isimlerini al
    warehouses = list(set(r["warehouse"] for r in negatifler))
    wh_map = {}
    for wh in frappe.get_all("Warehouse", filters={"name": ["in", warehouses]}, fields=["name", "warehouse_name"]):
        wh_map[wh.name] = wh.warehouse_name
    
    print("=" * 92)
    print("               GERÇEK NEGATİF STOK RAPORU (Bin Bazlı)")
    print("=" * 92)
    
    toplam_urun = len(negatifler)
    toplam_negatif_deger = sum(abs(r["stock_value"]) for r in negatifler if r["stock_value"] and r["stock_value"] < 0)
    
    print(f"Negatif Kalem Sayısı: {toplam_urun}")
    print(f"Toplam Negatif Stok Değeri: {toplam_negatif_deger:,.2f} TRY")
    print("-" * 92)
    print(f"{'Ürün Kodu':<18} {'Ürün Adı':<28} {'Depo':<24} {'Bakiye':>10} {'Değer (TRY)':>14}")
    print("-" * 92)
    
    for r in negatifler:
        item = item_map.get(r["item_code"], {})
        item_name = item.get("item_name", "???")
        wh_name = wh_map.get(r["warehouse"], r["warehouse"])
        deger = r["stock_value"] or 0
        
        if len(item_name) > 26:
            item_name = item_name[:24] + ".."
        if len(wh_name) > 22:
            wh_name = wh_name[:20] + ".."
        
        print(f"{r['item_code']:<18} {item_name:<28} {wh_name:<24} {r['actual_qty']:>10.2f} {deger:>14,.2f}")
    
    print("-" * 92)
    
    if toplam_urun == 0:
        print("\n✅ Tüm stoklar pozitif bakiyede!")
    else:
        print(f"\n⚠️  {toplam_urun} kalem ürün eksiye düşmüş durumda.")
    
    # DEPO BAZINDA ÖZET
    print("\n--- Depo Bazında Özet ---")
    depo_ozet = {}
    for r in negatifler:
        wh = wh_map.get(r["warehouse"], r["warehouse"])
        if wh not in depo_ozet:
            depo_ozet[wh] = {"adet": 0, "deger": 0}
        depo_ozet[wh]["adet"] += 1
        deger = r["stock_value"] or 0
        if deger < 0:
            depo_ozet[wh]["deger"] += abs(deger)
    
    for depo, info in sorted(depo_ozet.items()):
        print(f"  {depo}: {info['adet']} kalem, {info['deger']:,.2f} TRY negatif değer")
