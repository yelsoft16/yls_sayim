import frappe


def execute():
    item_code = "AMB 0019"
    print(f"=== {item_code} için onaylı belge engelleri ===\n")

    checks = [
        ("Stock Reconciliation Item", "Stock Reconciliation", "posting_date"),
        ("Stock Entry Detail", "Stock Entry", "posting_date"),
        ("Purchase Receipt Item", "Purchase Receipt", "posting_date"),
        ("Delivery Note Item", "Delivery Note", "posting_date"),
        ("Sales Invoice Item", "Sales Invoice", "posting_date"),
        ("Sales Order Item", "Sales Order", "transaction_date"),
        ("Purchase Order Item", "Purchase Order", "transaction_date"),
        ("Material Request Item", "Material Request", "transaction_date"),
    ]

    found_any = False
    total = 0
    for child_dt, parent_dt, date_field in checks:
        try:
            rows = frappe.db.sql(
                f"""
                SELECT c.parent, c.item_code, c.qty, p.docstatus, p.name,
                       p.{date_field} AS doc_date
                FROM `tab{child_dt}` c
                JOIN `tab{parent_dt}` p ON p.name = c.parent
                WHERE c.item_code = %s AND p.docstatus = 1
                ORDER BY p.{date_field} DESC, p.creation DESC
                """,
                (item_code,),
                as_dict=True,
            )
        except Exception as e:
            print(f"{parent_dt} sorgu hatası: {e}")
            continue

        if rows:
            found_any = True
            print(f"-- {parent_dt} ({len(rows)} kayıt) --")
            for r in rows:
                total += 1
                qty = getattr(r, 'qty', None)
                print(f"{r.doc_date} | {r.name} | docstatus={r.docstatus} | qty={qty}")
            print()

    if not found_any:
        print("Onaylı bağlı belge bulunamadı.")
    else:
        print(f"Toplam onaylı bağlı kayıt sayısı: {total}")

    item = frappe.get_doc("Item", item_code)
    print(f"\nItem ayarları: has_batch_no={getattr(item, 'has_batch_no', None)} | has_serial_no={getattr(item, 'has_serial_no', None)}")
    print("\nNot: Onaylı bağlı belge varsa ERPNext, Has Batch No alanını değiştirmeyi engeller.")
