import frappe


def execute():
    wo_name = "MFG-WO-2026-00109"
    print(f"=== {wo_name} İş Emri Detayı ===\n")

    if not frappe.db.exists("Work Order", wo_name):
        print(f"HATA: {wo_name} bulunamadı")
        # En son iş emirlerini listele
        print("\nSon iş emirleri:")
        for w in frappe.get_all("Work Order", fields=["name", "production_item", "qty", "status", "docstatus"], order_by="creation desc", page_length=10):
            print(f"  {w.name} | {w.production_item} | {w.qty} | durum={w.status} | docstatus={w.docstatus}")
        return

    wo = frappe.get_doc("Work Order", wo_name)
    print(f"Ürün: {wo.production_item} - {frappe.db.get_value('Item', wo.production_item, 'item_name')}")
    print(f"Miktar: {wo.qty}")
    print(f"Durum: {wo.status}")
    print(f"Docstatus: {wo.docstatus}")
    print(f"Üretilen: {wo.produced_qty}")
    print(f"Şirket: {wo.company}")
    print(f"Fg Warehouse: {wo.fg_warehouse}")
    print(f"Wip Warehouse: {wo.wip_warehouse}")
    print(f"BOM: {wo.bom_no}")
    print(f"Oluşturulma: {wo.creation}")
    print(f"Planlanan başlama: {wo.planned_start_date}")
    print(f"Gerçek başlama: {wo.actual_start_date}")

    # Bağlı stock entry'ler
    print("\n=== Bağlı Stock Entry'ler ===\n")
    ses = frappe.get_all("Stock Entry",
        filters={"work_order": wo_name},
        fields=["name", "stock_entry_type", "docstatus", "posting_date", "fg_completed_qty"],
        order_by="creation asc")
    for s in ses:
        print(f"  {s.name} | {s.stock_entry_type} | docstatus={s.docstatus} | tarih={s.posting_date} | fg={s.fg_completed_qty}")

    # Stock Entry üzerinden fg_completed_qty toplamı
    total_fg = sum((s.fg_completed_qty or 0) for s in ses)
    print(f"\nToplam fg_completed_qty: {total_fg}")
    print(f"Work Order qty: {wo.qty}")

    # Item üzerindeki accounting durumu
    print("\n=== Ürün Hesapları ===")
    for ic in [wo.production_item] + [r.item_code for r in wo.required_items]:
        if not frappe.db.exists("Item", ic):
            continue
        item = frappe.get_doc("Item", ic)
        for d in item.item_defaults or []:
            if getattr(d, "company", None) == wo.company:
                inv = getattr(d, "default_inventory_account", None)
                exp = getattr(d, "expense_account", None)
                print(f"  {ic:<14} | inv={inv} | exp={exp}")

    # Log
    print("\n=== Son yorum / log ===")
    for c in wo.get("comments", []) or []:
        print(f"  [{c.creation}] {c.by}: {c.content}")
    print(f"\n{wo.notes or '(not yok)'}")
