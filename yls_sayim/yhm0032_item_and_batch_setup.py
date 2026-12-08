import frappe


def execute():
    code = "YHM 0032"
    batch_name = "YHM 0032-2026/2026"
    item = frappe.get_doc("Item", code)
    batch = frappe.get_doc("Batch", batch_name)
    print("ITEM_KAYDI")
    for k, v in item.as_dict().items():
        if any(term in k.lower() for term in ("batch", "valuation", "inventory", "expense", "default", "stock")):
            print(f"{k}|{v}")
    print("\nBATCH_KAYDI")
    for k, v in batch.as_dict().items():
        print(f"{k}|{v}")

    print("\nBATCH_REFERANSLARI")
    for dt, field in [("Serial and Batch Entry", "batch_no"), ("Delivery Note Item", "batch_no"), ("Stock Entry Detail", "batch_no"), ("Purchase Receipt Item", "batch_no")]:
        if frappe.db.has_column(dt, field):
            print(f"{dt}|{frappe.db.count(dt, {field: batch_name})}")
    print("\nBUNDLE_REFERANSLARI")
    sbe = frappe.get_all("Serial and Batch Entry", filters={"batch_no": batch_name}, fields=["parent", "qty", "incoming_rate", "stock_value_difference"], order_by="creation")
    for e in sbe:
        b = frappe.db.get_value("Serial and Batch Bundle", e.parent, ["name", "voucher_type", "voucher_no", "warehouse", "type_of_transaction", "avg_rate", "total_amount", "docstatus"], as_dict=True)
        print(f"ENTRY|{e.as_dict()}|PARENT|{b}")

    print("\nSTOCK_ENTRY_00400_VARYASYONLARI")
    rows=frappe.get_all("Stock Entry", filters={"name": ["like", "%00400%"]}, fields=["name", "docstatus", "purpose", "posting_date", "posting_time", "modified"], order_by="name")
    for r in rows: print(r)
    print("\nTANI_TAMAMLANDI|Salt-okuma; hiçbir kayıt değişmedi.")
