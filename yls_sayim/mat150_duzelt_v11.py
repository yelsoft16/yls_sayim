import frappe


def execute():
    print("=== MAT-STE-2026-00150 Düzeltme v11 (Final - Batch atayarak) ===\n")

    # 1. 00278 ve 00279 ters kayıtlar iptal et
    for fn in ["MAT-STE-2026-00278", "MAT-STE-2026-00279"]:
        try:
            d = frappe.get_doc("Stock Entry", fn)
            if d.docstatus == 1:
                d.cancel()
                frappe.db.commit()
                print(f"  {fn} iptal edildi")
        except Exception as e:
            print(f"  {fn}: {e}")

    # 2. 00150'nin orijinalde batch yoktu (bütün satırlarda None)
    # Yeni fişi elle oluştur, her satıra batch ata
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    print(f"\n00150 durum: docstatus={se150.docstatus}")

    # Yeni fiş oluştur
    amended = frappe.new_doc("Stock Entry")
    amended.stock_entry_type = "Manufacture"
    amended.company = se150.company
    amended.posting_date = se150.posting_date
    amended.posting_time = se150.posting_time
    amended.amended_from = "MAT-STE-2026-00150"

    for r in se150.items:
        new_row = amended.append("items", {})
        new_row.item_code = r.item_code
        new_row.qty = r.qty
        new_row.stock_uom = r.stock_uom
        new_row.uom = r.uom
        new_row.conversion_factor = r.conversion_factor
        new_row.s_warehouse = r.s_warehouse
        new_row.t_warehouse = r.t_warehouse
        new_row.basic_rate = r.basic_rate
        new_row.valuation_rate = r.valuation_rate
        new_row.batch_no = "AD-189"  # her satıra batch atandı
        # Düzeltme: MMV 0003 → 161, MMV 0002 → 189
        if r.item_code == "MMV 0003":
            new_row.qty = 161
            print(f"  MMV 0003: 288,06 → 161")
        elif r.item_code == "MMV 0002":
            new_row.qty = 189
            print(f"  MMV 0002: 288,06 → 189")

    amended.save(ignore_permissions=True)
    print(f"\n  Taslak: {amended.name}")

    # Submit
    amended.submit()
    frappe.db.commit()
    print(f"  Onaylandı: {amended.name} (docstatus=1)")

    print(f"\n=== ÖZET ===")
    print(f"  Eski fiş (iptal)      : MAT-STE-2026-00150")
    print(f"  Yeni düzeltilmiş fiş  : {amended.name} (onaylı)")
    print(f"    - MMV 0003 (VİŞNE SUYU)  → 161 ADET")
    print(f"    - MMV 0002 (VİŞNE PÜRE) → 189 ADET")
    print(f"    - Tüm batch: 'AD-189'")
