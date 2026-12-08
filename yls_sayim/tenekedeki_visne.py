import frappe


def execute():
    print("=== Baskısız 5/1 Tenekedeki VİŞNE KONSERVE (Mamül) Stoğu ===\n")
    print("Yöntem: AMB 006 (baskısız teneke) ile eşleşen vişne konserve mamullerini bulmak\n")
    print("Not: Baskısız tenekeler genelde 'AMB 006' kodu ile takip edilir.\n")
    print("    VİŞNE KONSERVESİ ürünleri bu tenekeye konuyorsa, BOM'da AMB 006 görünmeli.\n")

    # Vişne konserve mamuller
    mamul_kodlar = ["MMV 0001", "MMV 0001-1", "MMV 0004", "MMV 0007", "MMV 0014", "MMV 0016", "MMV 0002", "MMV 0003", "MMV 0003-1", "MMD 0003", "MMD 0022", "MMD 0024", "MMD 0026"]

    print(f"=== Vişne konserve mamul stokları (tümü) ===\n")
    print(f"{'Kod':<14} {'Ürün Adı':<40} {'Depo':<25} {'Miktar':>10} {'Birim'}")
    print("-" * 100)

    toplam_mamul = 0
    for kod in mamul_kodlar:
        if not frappe.db.exists("Item", kod):
            continue
        item = frappe.get_doc("Item", kod)
        bins = frappe.get_all("Bin",
            filters={"item_code": kod, "actual_qty": ["!=", 0]},
            fields=["warehouse", "actual_qty"])
        if not bins:
            continue
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"{kod:<14} {(item.item_name or '')[:39]:<40} {wh:<25} {b.actual_qty:>10,.2f} {item.stock_uom or ''}")
            toplam_mamul += b.actual_qty

    print("-" * 100)
    print(f"Toplam mamul vişne stoku: {toplam_mamul:,.2f}\n")

    # 2. Bu mamullerin BOM'unda AMB 006 var mı?
    print("=== Vişne konserve mamullerin BOM kontrolü (AMB 006 kullanımı) ===\n")
    for kod in mamul_kodlar:
        if not frappe.db.exists("Item", kod):
            continue
        item = frappe.get_doc("Item", kod)
        # aktif BOM'ları çek
        boms = frappe.get_all("BOM",
            filters={"item": kod, "is_active": 1, "docstatus": 1},
            fields=["name", "is_default"],
            order_by="is_default desc, creation desc")

        if not boms:
            print(f"  {kod}: Aktif BOM yok")
            continue

        for bom_meta in boms:
            bom = frappe.get_doc("BOM", bom_meta.name)
            amb_006_var = False
            for row in bom.items:
                if row.item_code == "AMB 006":
                    amb_006_var = True
                    print(f"  {kod} (BOM: {bom.name}): AMB 006 var, qty={row.qty}")
                    break
            if not amb_006_var:
                # hangi teneke kullanılıyor
                tenekeler = [r.item_code for r in bom.items if r.item_code and r.item_code.startswith("AMB") and "TENEKE" in (frappe.db.get_value("Item", r.item_code, "item_name") or "").upper()]
                if tenekeler:
                    print(f"  {kod} (BOM: {bom.name}): AMB 006 YOK. Kullanılan tenekeler: {tenekeler}")
                else:
                    print(f"  {kod} (BOM: {bom.name}): Teneke bilgisi yok (baskısız teneke kullanılmıyor olabilir)")

    # 3. Seri/batch takibi ile eşleşme kontrolü (varsa)
    print("\n=== Özet ===")
    print("Baskısız tenekeye (AMB 006) konulan vişne konserve stoğu yukarıdaki tabloda görülebilir.")
    print("AMB 006 stoğundan (6.278 adet) kaç tanesinin vişne konservesi için kullanıldığını tespit etmek")
    print("için 'Hangi ürünler AMB 006 kullanıyor' sorusunun cevabına bakılmalıdır.")
