import frappe

ITEMS = ["HM SU", "MMA 0001-1", "MMA 0001", "MMT 0001", "AMB 0009", "MMP 0002",
         "MME 0001", "MML 0006", "AMB 0114", "AMB 0018"]


def execute():
    print("NOW|", frappe.utils.now())
    for kod in ITEMS:
        bins = frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, ordered_qty,
            planned_qty, reserved_qty_for_production, projected_qty
            FROM tabBin WHERE item_code=%s AND projected_qty < 0""", kod, as_dict=True)
        it = frappe.db.get_value("Item", kod, ["item_name", "item_group", "stock_uom",
            "is_stock_item", "has_batch_no", "disabled"], as_dict=True)
        print("ITEM|", kod, "|", dict(it) if it else "YOK")
        for b in bins:
            print("   BIN|", dict(b))
        mv = frappe.db.sql("""SELECT voucher_type, COUNT(*) n, SUM(actual_qty) net
            FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
            GROUP BY voucher_type""", kod, as_dict=True)
        print("   HAREKET|", [dict(m) for m in mv])
    print("== HM SU SON 10 SLE ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code='HM SU' AND is_cancelled=0
        ORDER BY posting_date DESC, creation DESC LIMIT 10""", as_dict=True):
        print("SLE|", dict(r))
    print("== MMA 0001-1 SON 10 SLE ==")
    for r in frappe.db.sql("""SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty,
        qty_after_transaction FROM `tabStock Ledger Entry` WHERE item_code='MMA 0001-1' AND is_cancelled=0
        ORDER BY posting_date DESC, creation DESC LIMIT 10""", as_dict=True):
        print("SLE_MMA|", dict(r))