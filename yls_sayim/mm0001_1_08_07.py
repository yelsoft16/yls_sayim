import frappe


def execute():
    tarih = "2026-07-08"
    print(f"=== {tarih} tarihli MMV 0001-1 (FURİSAN) üretim fişleri ===\n")

    # Önce 8 Temmuz'daki tüm manufacture fişlerini bul
    fisler = frappe.db.sql("""
        SELECT ste.name, ste.posting_date, ste.creation, ste.work_order
        FROM `tabStock Entry` ste
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date = %s
          AND ste.name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code = 'MMV 0001-1')
        ORDER BY ste.creation ASC
    """, (tarih,), as_dict=True)

    if not fisler:
        print(f"{tarih} tarihinde MMV 0001-1 üretim fişi bulunamadı.")
        return

    print(f"Toplam {len(fisler)} üretim fişi bulundu.\n")

    for f in fisler:
        saat = str(f.creation.time())[:5] if f.creation else "?"
        print(f"--- {f.name} | Saat: {saat} | WO: {f.work_order} ---")
        # By product ve fg satırlarını göster
        satirlar = frappe.db.sql("""
            SELECT item_code, item_name, qty, stock_uom, s_warehouse, t_warehouse
            FROM `tabStock Entry Detail`
            WHERE parent = %s
            ORDER BY idx ASC
        """, (f.name,), as_dict=True)

        for r in satirlar:
            sw = (r.s_warehouse or '').replace(' - FURISAN', '')
            tw = (r.t_warehouse or '').replace(' - FURISAN', '')
            print(f"  {r.item_code:<14} {(r.item_name or '')[:38]:<38} {r.qty:>10,.2f} {r.stock_uom or '':<6} {sw:<22} -> {tw}")
        print()
