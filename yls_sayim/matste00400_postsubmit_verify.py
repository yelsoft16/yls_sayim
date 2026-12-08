import frappe


def execute():
    name = "MAT-STE-2026-00400"
    doc = frappe.get_doc("Stock Entry", name)
    fg = next(r for r in doc.items if r.is_finished_item)
    batch_entries = frappe.db.sql(
        """
        SELECT batch_no, qty, incoming_rate, stock_value_difference
        FROM `tabSerial and Batch Entry`
        WHERE parent=%s ORDER BY idx
        """, (fg.serial_and_batch_bundle,), as_dict=True,
    )
    sles = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value_difference
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Stock Entry' AND voucher_no=%s AND is_cancelled=0
        ORDER BY item_code, warehouse
        """, (name,), as_dict=True,
    )
    bins = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, stock_value, valuation_rate
        FROM `tabBin`
        WHERE (item_code='MMD 0028' AND warehouse='Sevkiyat - FURISAN')
           OR (item_code='YHM 0032' AND warehouse='Yardımcı Malzeme - FURISAN')
        ORDER BY item_code
        """, as_dict=True,
    )
    print(f"BELGE|{name}|status={doc.docstatus}|purpose={doc.purpose}|wo={doc.work_order}|post={doc.posting_date} {doc.posting_time}")
    print(f"MAMUL|item={fg.item_code}|qty={fg.qty}|warehouse={fg.t_warehouse}|bundle={fg.serial_and_batch_bundle}")
    print(f"PARTI_GIRISLERI|{batch_entries}")
    print(f"SLE|{sles}")
    print(f"BIN|{bins}")
