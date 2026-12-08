import frappe


def execute():
    item_code = "MMV 0001-1"
    today = frappe.utils.today()
    print(f"=== {item_code} - İş Emirlerinden Çıkan Üretim (2026 - {today} dahil) ===\n")

    # 1. Work Order'lar
    wos = frappe.get_all("Work Order",
        filters={"production_item": item_code, "docstatus": ["in", [0, 1, 2]]},
        fields=["name", "qty", "produced_qty", "status", "creation"],
        order_by="creation asc")
    
    wos_2026 = [w for w in wos if str(w.creation) >= "2026-01-01"]
    
    if not wos_2026:
        print("2026 yılı içinde Work Order bulunamadı.")
        return

    print(f"--- {len(wos_2026)} İŞ EMRİ ---\n")
    print(f"{'İş Emri':<22} {'Durum':<14} {'Plan':>10} {'Üretilen':>10} {'Tarih'}")
    print("-" * 80)
    toplam_plan = 0
    toplam_uretilen = 0
    for w in wos_2026:
        toplam_plan += w.qty or 0
        toplam_uretilen += w.produced_qty or 0
        tarih = str(w.creation)[:10]
        print(f"{w.name:<22} {w.status:<14} {w.qty or 0:>10.0f} {w.produced_qty or 0:>10.0f} {tarih}")
    print("-" * 80)
    print(f"Planlanan toplam : {toplam_plan:,.0f}")
    print(f"Üretilen toplam  : {toplam_uretilen:,.0f}")

    # 2. Stock Entry Detail üzerinden sadece Manufacture ve fg = MMV 0001-1
    print(f"\n--- Stok Fişi Detay (Sadece MMV 0001-1) ---\n")
    rows = frappe.db.sql("""
        SELECT sed.parent AS se, sed.qty, sed.t_warehouse, ste.work_order,
               ste.posting_date, ste.creation AS se_creation
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
        WHERE sed.item_code = %s
          AND ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND %s
        ORDER BY ste.posting_date ASC, ste.creation ASC
    """, (item_code, today), as_dict=True)

    print(f"{'Stok Fişi':<22} {'İş Emri':<22} {'Tarih':<12} {'Depo':<25} {'Miktar':>8}")
    print("-" * 95)
    toplam_se = 0
    for r in rows:
        toplam_se += r.qty
        wh = (r.t_warehouse or '').replace(' - FURISAN', '')
        print(f"{r.se:<22} {(r.work_order or '-'):<22} {str(r.posting_date):<12} {wh:<25} {r.qty:>8.0f}")
    print("-" * 95)
    print(f"\nİŞ EMRİNDEN ÇIKAN TOPLAM: {toplam_se:,.0f} ADET")
    print(f"İşlem sayısı: {len(rows)}")
