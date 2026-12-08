import frappe


def execute():
    item_code = "HMİ 0002"
    docname = "MAT-ARE-2026-00120"

    print("=== ÜRÜN KARTI / KABUL DEPOSU ===")
    if frappe.db.exists("Item", item_code):
        item = frappe.get_doc("Item", item_code)
        print(f"Item: {item.name} - {item.item_name}")
        print(f"Stok UOM: {item.stock_uom}")
        print(f"Varsayılan depo alanı: {getattr(item, 'default_warehouse', None)}")
        print("\nItem Defaults:")
        if getattr(item, 'item_defaults', None):
            for d in item.item_defaults:
                print(f"  Şirket: {getattr(d, 'company', None)} | Kabul/Varsayılan depo: {getattr(d, 'default_warehouse', None)}")
        else:
            print("  Yok")
    else:
        print("Item bulunamadı")

    print("\n=== BELGE ARAMA ===")
    doctypes = ["Stock Entry", "Purchase Receipt", "Delivery Note", "Sales Invoice", "Stock Reconciliation", "Material Request"]
    found = []
    for dt in doctypes:
        if frappe.db.exists(dt, docname):
            found.append((dt, docname))
    if not found:
        print(f"'{docname}' adıyla standart doctypelerde kayıt bulunamadı.")
    else:
        for dt, name in found:
            print(f"Bulundu: {dt} / {name}")

    # Ayrıntılı kontrol: HMİ 0002'nin geçtiği MAT-ARE-2026-00120 benzeri belge satırları
    print("\n=== HMİ 0002 ile ilgili son hareketler ===")
    rows = frappe.db.sql("""
        SELECT voucher_type, voucher_no, posting_date, warehouse, actual_qty, qty_after_transaction, batch_no
        FROM `tabStock Ledger Entry`
        WHERE item_code = %s
        ORDER BY posting_date DESC, creation DESC
        LIMIT 12
    """, (item_code,), as_dict=True)
    for r in rows:
        print(f"{r.posting_date} | {r.voucher_type} | {r.voucher_no} | qty={r.actual_qty:+.2f} | bakiye={r.qty_after_transaction:.2f} | {r.warehouse} | batch={r.batch_no or 'YOK'}")

    # MAT-ARE prefix araması
    print("\n=== MAT-ARE-2026-00120 prefix araması ===")
    any_rows = []
    for table, fields in [
        ("Stock Entry", "name, stock_entry_type, docstatus, work_order, posting_date"),
        ("Stock Entry Detail", "parent, item_code, qty, batch_no, s_warehouse, t_warehouse"),
        ("Stock Ledger Entry", "voucher_type, voucher_no, item_code, actual_qty, warehouse, batch_no, posting_date"),
        ("Purchase Receipt", "name, docstatus, posting_date, supplier"),
        ("Delivery Note", "name, docstatus, posting_date, customer"),
        ("Sales Invoice", "name, docstatus, posting_date, customer"),
        ("Stock Reconciliation", "name, docstatus, posting_date, purpose"),
    ]:
        try:
            q = f"SELECT {fields} FROM `tab{table}` WHERE name = %s LIMIT 5"
            res = frappe.db.sql(q, (docname,), as_dict=True)
            if res:
                any_rows.append((table, res))
        except Exception as e:
            print(f"Tablo {table} sorgusunda hata: {e}")
    if any_rows:
        for table, res in any_rows:
            print(f"\n{table}:")
            for row in res:
                print(row)
    else:
        print("Standart tablolarda name eşleşmesi yok.")
