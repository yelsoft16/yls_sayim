import frappe


def execute():
    item_code = "MME 0013"
    bom_name = "BOM-MME 0013-003"

    print(f"=== {item_code} | BOM Referansı: {bom_name} ===\n")

    if frappe.db.exists("BOM", bom_name):
        bom = frappe.get_doc("BOM", bom_name)
        print(f"BOM: {bom.name} | Item: {bom.item} | Default: {bom.is_default} | Active: {bom.is_active}")
        print("\nBOM Malzemeleri:")
        for i, row in enumerate(bom.items, 1):
            print(f"  {i}. {row.item_code} | {row.qty} | {frappe.db.get_value('Item', row.item_code, 'item_name') or ''}")
    else:
        print("BOM bulunamadi")
        return

    print("\n=== Haziran 2026 MME 0013 Uretim Fisleri ===\n")
    wos = frappe.get_all(
        "Work Order",
        filters={
            "production_item": item_code,
            "creation": ["between", ["2026-06-01", "2026-06-30 23:59:59"]],
            "docstatus": ["in", [0, 1, 2]],
        },
        fields=["name", "qty", "status", "docstatus", "bom_no", "production_item", "creation"],
        order_by="creation asc",
    )
    
    if not wos:
        print("Haziran ayında iş emri bulunamadı.")
        return

    total = 0
    for wo in wos:
        bom_used = wo.bom_no or "YOK"
        item_name = frappe.db.get_value("Item", wo.production_item, "item_name") or wo.production_item
        print(f"\nWO: {wo.name} | Durum: {wo.status} | Miktar: {wo.qty} | BOM: {bom_used}")
        print(f"  Ürün: {wo.production_item} - {item_name}")
        total += (wo.qty or 0)
        
        # related stock entry if any
        ses = frappe.get_all(
            "Stock Entry",
            filters={"work_order": wo.name},
            fields=["name", "stock_entry_type", "docstatus", "posting_date"],
            order_by="posting_date asc"
        )
        for se in ses:
            print(f"  Stock Entry: {se.name} | Tip: {se.stock_entry_type} | Docstatus: {se.docstatus} | Tarih: {se.posting_date}")

    print(f"\nHaziran toplam WO miktarı: {total}")

    print("\n=== BOM-MME 0013-003'e göre yeniden düzenlenmiş özet ===\n")
    # We print the production list in the same order but mark the BOM version used/desired.
    for wo in wos:
        print(f"  {wo.name} -> {wo.qty} adet | BOM hedefi: {bom_name} | Mevcut BOM: {wo.bom_no or 'YOK'}")
