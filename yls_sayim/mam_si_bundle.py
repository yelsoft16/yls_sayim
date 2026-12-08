import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT sabb.name, sabb.voucher_no, sabb.type_of_transaction, sabb.total_qty, sabb.docstatus
        FROM `tabSerial and Batch Bundle` sabb
        WHERE sabb.voucher_type='Sales Invoice'
        ORDER BY sabb.creation DESC
        LIMIT 3
        """,
        as_dict=True,
    )
    print(f"SALES_INVOICE_BUNDLE|{len(rows)}")
    for r in rows:
        doc = frappe.get_doc("Serial and Batch Bundle", r.name)
        print(
            f"B|{doc.name}|voucher={doc.voucher_no}|type={doc.type_of_transaction}|"
            f"item={doc.item_code}|warehouse={doc.warehouse}|posting={doc.posting_datetime}|"
            f"qty={doc.total_qty}|amt={doc.total_amount}|vd={doc.voucher_detail_no}|is_outward={doc.is_outward}"
        )
        for e in doc.entries:
            print(f"  E|batch={e.batch_no}|qty={e.qty}|incoming={e.incoming_rate}|svd={e.stock_value_difference}")
        print(" ---")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")