import frappe


def execute():
    code = "YHM 0032"
    print("YHM0032_TASLAK_STOK_FISLERI")
    docs = frappe.db.sql(
        """
        SELECT se.name, se.docstatus, se.purpose, se.posting_date, se.posting_time, se.modified,
               sed.idx, sed.qty, sed.s_warehouse, sed.t_warehouse, sed.basic_rate,
               sed.basic_amount, sed.allow_zero_valuation_rate, sed.batch_no,
               sed.serial_and_batch_bundle
        FROM `tabStock Entry` se
        JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.docstatus=0 AND sed.item_code=%s
        ORDER BY se.modified DESC, sed.idx
        """, (code,), as_dict=True)
    for r in docs:
        print(f"{r.name}|{r.purpose}|post={r.posting_date} {r.posting_time}|modified={r.modified}|idx={r.idx}|qty={r.qty}|src={r.s_warehouse or '-'}|tgt={r.t_warehouse or '-'}|rate={r.basic_rate}|amount={r.basic_amount}|zero={r.allow_zero_valuation_rate}|batch={r.batch_no or '-'}|bundle={r.serial_and_batch_bundle or '-'}")
        if r.serial_and_batch_bundle:
            h = frappe.db.get_value("Serial and Batch Bundle", r.serial_and_batch_bundle, ["warehouse", "type_of_transaction", "avg_rate", "total_amount", "voucher_type", "voucher_no"], as_dict=True)
            e = frappe.get_all("Serial and Batch Entry", filters={"parent": r.serial_and_batch_bundle}, fields=["batch_no", "qty", "incoming_rate", "stock_value_difference"], order_by="idx")
            print(f"  BUNDLE|{h}"); print(f"  ENTRIES|{[x.as_dict() for x in e]}")

    print("\nYHM0032_PARTILER")
    batches = frappe.get_all("Batch", filters={"item": code}, fields=["name", "disabled", "manufacturing_date", "expiry_date", "reference_doctype", "reference_name", "use_batchwise_valuation"], order_by="creation")
    for b in batches:
        print(b)

    print("\nSON_TASLAKLAR")
    x = frappe.get_all("Stock Entry", filters={"docstatus": 0}, fields=["name", "purpose", "posting_date", "posting_time", "modified"], order_by="modified desc", page_length=30)
    for d in x:
        print(f"{d.name}|{d.purpose}|{d.posting_date} {d.posting_time}|{d.modified}")
