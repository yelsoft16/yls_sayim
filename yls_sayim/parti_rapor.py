import frappe


def execute():
    parti = "E2026/5"
    item_code = "HME 0003"
    
    print(f"=== {parti} ({item_code} - ELMA GRANNY) Kapsamli Tarama ===\n")
    
    # 1. Batch'in kendisi
    batch = frappe.get_doc("Batch", parti)
    print(f"Batch: {batch.name} | Urun: {batch.item}")
    print(f"  Referans: {getattr(batch, 'reference_doctype', 'YOK')} / {getattr(batch, 'reference_name', 'YOK')}")
    print(f"  Parti qty: {getattr(batch, 'batch_qty', 'YOK')}")
    
    # 2. Stock Entry Detail - tum batch_no'lu kayitlar
    sed = frappe.db.sql("""
        SELECT parent, item_code, qty, batch_no, s_warehouse, t_warehouse, creation
        FROM `tabStock Entry Detail`
        WHERE batch_no = %s
        ORDER BY creation
    """, (parti,), as_dict=True)
    
    print(f"\n📋 Stock Entry Detail'de '{parti}' ({len(sed)} kayit):\n")
    
    for s in sed:
        ste = frappe.get_doc("Stock Entry", s.parent)
        durum = {0: "Taslak", 1: "Onayli", 2: "Iptal"}.get(ste.docstatus, "?")
        wo = ste.work_order or ""
        if wo:
            pi = frappe.db.get_value("Work Order", wo, "production_item")
            urun = frappe.db.get_value("Item", pi, "item_name") or pi
            wo_info = f"{wo} → {urun}"
        else:
            wo_info = "-"
        
        print(f"  {s.parent} ({durum}) | {s.item_code} | qty={s.qty} | "
              f"{'GIRIS' if s.t_warehouse else 'CIKIS'} | {wo_info}")
    
    # 3. Purchase Receipt'te var mi?
    pr = frappe.db.sql("""
        SELECT parent, item_code, qty, batch_no, warehouse
        FROM `tabPurchase Receipt Item`
        WHERE batch_no = %s
    """, (parti,), as_dict=True)
    if pr:
        print(f"\n📥 Purchase Receipt'te ({len(pr)} kayit):")
        for p in pr:
            print(f"  {p.parent} | {p.item_code} | qty={p.qty} | {p.warehouse}")
    
    # 4. SLE'de batch_no ile
    sle_batch = frappe.db.sql("""
        SELECT posting_date, voucher_type, voucher_no, item_code, 
               actual_qty, warehouse, batch_no
        FROM `tabStock Ledger Entry`
        WHERE batch_no = %s
        ORDER BY posting_date, creation
    """, (parti,), as_dict=True)
    
    print(f"\n📊 SLE'de '{parti}' ({len(sle_batch)} kayit):")
    if sle_batch:
        for s in sle_batch:
            print(f"  {s.posting_date} | {s.voucher_no} | {s.item_code} | "
                  f"qty={s.actual_qty} | {s.warehouse}")
    else:
        print("  SLE'de batch_no kaydi YOK!")
        # Belki SLE'de batch farkli formatta
        print("\n  SLE'de HME 0003 + batch sorgusu:")
        sle_item = frappe.db.sql("""
            SELECT posting_date, voucher_type, voucher_no,
                   actual_qty, warehouse, batch_no
            FROM `tabStock Ledger Entry`
            WHERE item_code = %s AND batch_no IS NOT NULL AND batch_no != ''
            ORDER BY posting_date DESC, creation DESC
            LIMIT 20
        """, (item_code,), as_dict=True)
        for s in sle_item:
            print(f"    {s.posting_date} | {s.voucher_no} | batch={s.batch_no} | "
                  f"qty={s.actual_qty} | {s.warehouse}")
