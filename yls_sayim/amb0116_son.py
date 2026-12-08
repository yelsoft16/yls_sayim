import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("QUEUE116|", frappe.db.sql("""SELECT name, status FROM `tabRepost Item Valuation`
        WHERE item_code='AMB 0116' AND status IN ('Queued','In Progress')""", as_dict=True))
    print("QUEUE_GENEL|", frappe.db.sql(
        "SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    it = frappe.db.get_value("Item", "AMB 0116", ["has_batch_no", "disabled"], as_dict=True)
    print("ITEM|", it)
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code='AMB 0116'""", as_dict=True))
    print("BATCH|", frappe.db.sql("""SELECT name, batch_qty, use_batchwise_valuation FROM `tabBatch`
        WHERE item='AMB 0116'""", as_dict=True))
    print("SABB|", frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code='AMB 0116' ORDER BY sabb.creation""", as_dict=True))
    print("SLE|", frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, actual_qty,
        qty_after_transaction, batch_no FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0116' AND is_cancelled=0 ORDER BY creation DESC LIMIT 6""", as_dict=True))
    b = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) FROM `tabBin` WHERE item_code='AMB 0116'")[0][0]
    bt = frappe.db.sql("SELECT COALESCE(SUM(batch_qty),0) FROM `tabBatch` WHERE item='AMB 0116'")[0][0]
    print(f"TUTARLILIK| Bin={b} | BatchQty={bt} |", "OK" if abs(b - bt) < 0.001 else "FARK!")
    print("DONE|", frappe.utils.now())