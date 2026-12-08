import frappe


def execute():
    old = "MMT 0001-20260430"
    print(f"HEDEF|ESKI_PARTI={old}")
    print("\nBATCH_KAYDI")
    batch = frappe.db.get_value(
        "Batch", old,
        ["name", "item", "disabled", "expiry_date", "manufacturing_date", "creation", "modified"],
        as_dict=True,
    )
    print(batch or "BULUNAMADI")

    print("\n23.06.2026_CALLI_PASTACILIK_SEVK")
    dn_rows = frappe.db.sql(
        """
        SELECT dn.name evrak, dn.posting_date, dn.posting_time, dn.customer,
               dni.name satir_adi, dni.item_code, dni.item_name, dni.qty, dni.stock_uom,
               dni.serial_and_batch_bundle
        FROM `tabDelivery Note` dn
        JOIN `tabDelivery Note Item` dni ON dni.parent=dn.name
        WHERE dn.docstatus=1
          AND dn.posting_date='2026-06-23'
          AND (dn.customer LIKE %s OR dn.customer_name LIKE %s)
        ORDER BY dn.posting_time, dn.name, dni.idx
        """, ("%ÇALLI%", "%ÇALLI%"), as_dict=True,
    )
    for r in dn_rows:
        print(f"DN|{r.evrak}|{r.posting_date} {r.posting_time}|{r.customer}|{r.item_code} - {r.item_name}|qty={r.qty} {r.stock_uom}|bundle={r.serial_and_batch_bundle or '-'}")
        if r.serial_and_batch_bundle:
            entries = frappe.get_all("Serial and Batch Entry", filters={"parent": r.serial_and_batch_bundle}, fields=["batch_no", "qty"], order_by="idx")
            print(f"  BUNDLE_ENTRIES|{[(e.batch_no, e.qty) for e in entries]}")

    print("\nPARTI_REFERANSLARI")
    checks = [
        ("Serial and Batch Entry", "batch_no"),
        ("Stock Entry Detail", "batch_no"),
        ("Delivery Note Item", "batch_no"),
        ("Purchase Receipt Item", "batch_no"),
        ("Stock Ledger Entry", "batch_no"),
    ]
    for doctype, field in checks:
        if frappe.db.has_column(doctype, field):
            n = frappe.db.count(doctype, {field: old})
            print(f"{doctype}.{field}|{n}")

    print("\nSABB_REFERANSLARI")
    n = frappe.db.count("Serial and Batch Entry", {"batch_no": old})
    print(f"Serial and Batch Entry.batch_no|{n}")
    print("TANILAMA_TAMAMLANDI|Salt-okuma; degisiklik yapilmadi.")
