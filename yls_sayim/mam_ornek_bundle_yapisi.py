import frappe


def execute():
    # Örnek: Sales Invoice veya Delivery Note bağlı, MMK 0016/yeni partili bir bundle yapısı
    bundles = frappe.db.sql(
        """
        SELECT sabb.name, sabb.voucher_type, sabb.voucher_no, sabb.type_of_transaction,
               sabb.warehouse, sabb.posting_datetime, sabb.total_qty, sabb.total_amount, sabb.docstatus,
               sabb.is_cancelled
        FROM `tabSerial and Batch Bundle` sabb
        WHERE sabb.voucher_type IN ('Sales Invoice','Delivery Note')
          AND EXISTS (SELECT 1 FROM `tabSerial and Batch Entry` e WHERE e.parent=sabb.name AND e.batch_no LIKE 'MMK 0016-2025%')
        ORDER BY sabb.creation DESC
        LIMIT 5
        """,
        as_dict=True,
    )
    print(f"ORNEK_BUNDLE|{len(bundles)}")
    for b in bundles:
        print(f"BUNDLE|{b.name}|{b.voucher_type}|{b.voucher_no}|{b.type_of_transaction}|{b.warehouse}|posting={b.posting_datetime}|qty={b.total_qty}|amt={b.total_amount}|docstatus={b.docstatus}|cancelled={b.is_cancelled}")
        if frappe.db.exists("Serial and Batch Bundle", b.name):
            doc = frappe.get_doc("Serial and Batch Bundle", b.name)
            try:
                print(f"  vd_no={doc.voucher_detail_no}|item={doc.item_code}|set_outward={doc.is_outward}|from_warehouse={doc.from_warehouse or '-'}|to_warehouse={doc.to_warehouse or '-'}")
            except Exception as ex:
                print(f"  hata:{ex}")
            for e in doc.entries:
                print(f"  ENTRY|batch={e.batch_no}|qty={e.qty}|rate={e.incoming_rate or e.rate or '-'}|sw={e.s_warehouse or '-'}|tw={e.t_warehouse or '-'}|idx={e.idx}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")