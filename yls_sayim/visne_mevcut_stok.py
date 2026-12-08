import frappe


def execute():
    today = frappe.utils.today()
    print(f"=== {today} itibarıyla mevcut VİŞNE stoğu ===\n")
    print("Stok kaynağı: Bin tablosu (anlık bakiye)\n")

    # vişne ile ilişkili tüm itemler
    items = frappe.get_all("Item",
        filters={
            "item_name": ["like", "%VİŞNE%"],
            "is_stock_item": 1
        },
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc")

    print(f"Vişne ile ilişkili item sayısı: {len(items)}\n")

    if not items:
        print("Vişne ürünü bulunamadı.")
        return

    toplam = 0
    pozitif_toplam = 0
    print(f"{'Ürün':<14} {'Ürün Adı':<35} {'Depo':<28} {'Miktar':>12} {'Birim'}")
    print("-" * 110)

    grp = {}
    for item in items:
        bins = frappe.get_all("Bin",
            filters={"item_code": item.name},
            fields=["warehouse", "actual_qty"])
        for b in bins:
            key = (item.name, item.item_name, item.stock_uom, b.warehouse)
            grp[key] = b.actual_qty

    # Sıfır olmayanları göster
    sirali = sorted(grp.items(), key=lambda x: (x[0][0], x[0][3]))
    for (kod, ad, uom, wh), qty in sirali:
        if qty != 0:
            wh_clean = (wh or '').replace(' - FURISAN', '')
            print(f"{kod:<14} {(ad or '')[:34]:<35} {wh_clean:<28} {qty:>12,.2f} {uom or ''}")
            toplam += qty
            if qty > 0:
                pozitif_toplam += qty

    print("-" * 110)
    print(f"Net stok (tüm bakiyeler): {toplam:,.2f}")
    print(f"Pozitif stok toplamı: {pozitif_toplam:,.2f}")

    # Sadece vişne hammaddesi
    print(f"\n=== ÖZET: Sadece VİŞNE Hammadde / Yarı Mamul (HMV / YMV / YMM) ===\n")
    print(f"{'Ürün':<14} {'Ürün Adı':<35} {'Toplam (Tüm Depolar)':>22} {'Birim'}")
    print("-" * 80)
    hammadde_toplam = 0
    for (kod, ad, uom, wh), qty in sirali:
        if kod.startswith(("HMV", "YMV", "YMM")) and any(k in (ad or "").upper() for k in ["VİŞNE", "VISNE", "VISTNE"]):
            hammadde_toplam += qty
            print(f"{kod:<14} {(ad or '')[:34]:<35} {qty:>22,.2f} {uom or ''}")
    print("-" * 80)
    print(f"Hammadde/Yarı Mamul Net: {hammadde_toplam:,.2f}")
