import frappe


def execute():
    print("=== MMD 0022 Ürün Bilgisi ve Mevcut Durum ===\n")

    # MMD 0022 Item bilgisi
    item = frappe.get_doc("Item", "MMD 0022")
    print(f"Item: {item.name} - {item.item_name}")
    print(f"Item Group: {item.item_group}")
    print(f"Stock UOM: {item.stock_uom}")
    print(f"Has Batch: {getattr(item, 'has_batch_no', 0)}")

    # Mevcut stok
    print("\n=== MMD 0022 Mevcut Stok ===")
    bins = frappe.get_all("Bin", filters={"item_code": "MMD 0022", "actual_qty": ["!=", 0]}, fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f}")

    # 00279 ters kayıt
    print("\n=== 00279 Ters Kayıt ===")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"  docstatus: {d.docstatus}")
    for r in d.items:
        wh = (r.t_warehouse or r.s_warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.item_code} | {r.qty} | {wh} | batch={r.batch_no}")

    # Son MMD 0022 üretimleri (BOM bilgisi)
    print("\n=== MMD 0022 Son Üretim Fişleri ===")
    rows = frappe.db.sql("""
        SELECT ste.name, ste.posting_date, ste.creation, ste.work_order
        FROM `tabStock Entry` ste
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code = 'MMD 0022')
        ORDER BY ste.creation DESC
        LIMIT 5
    """, as_dict=True)
    for r in rows:
        saat = str(r.creation.time())[:5] if r.creation else "?"
        print(f"  {r.name} | {r.posting_date} {saat} | WO: {r.work_order}")

    # MMD 0022 BOM kontrolü (YMV 0002 var mı?)
    print("\n=== MMD 0022 Aktif BOM ===")
    boms = frappe.get_all("BOM", filters={"item": "MMD 0022", "is_active": 1, "docstatus": 1}, fields=["name", "is_default"], order_by="is_default desc, creation desc")
    for bom in boms:
        b = frappe.get_doc("BOM", bom.name)
        ymv_var = False
        for r in b.items:
            if r.item_code == "YMV 0002":
                ymv_var = True
                print(f"  {bom.name} (default={bom.is_default}): YMV 0002 VAR, qty={r.qty}")
        if not ymv_var:
            # tenekeler
            tenekeler = [r.item_code for r in b.items if r.item_code and r.item_code.startswith("AMB")]
            print(f"  {bom.name} (default={bom.is_default}): YMV 0002 YOK. AMB kodları: {tenekeler}")
