import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) Fruktoz girişi (MAT-STE-2026-00737) güncel durum ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, owner, modified, modified_by,
                      amended_from, total_incoming_value
               FROM `tabStock Entry` WHERE name='MAT-STE-2026-00737'""", as_dict=True):
        print("SE737|", r)
    for it in frappe.db.sql(
            """SELECT idx, item_code, qty, basic_rate, amount, batch_no
               FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00737'""", as_dict=True):
        print("  IT|", it)
    print("AMENDED_TO|", frappe.get_all("Stock Entry", filters={"amended_from": "MAT-STE-2026-00737"},
                                        fields=["name", "docstatus", "creation", "owner"]))
    for c in frappe.get_all("Comment", filters={"reference_doctype": "Stock Entry",
                                                "reference_name": "MAT-STE-2026-00737"},
                            fields=["creation", "owner", "content"], order_by="creation desc", limit=5):
        print("  CM|", c)
    for v in frappe.get_all("Version", filters={"ref_doctype": "Stock Entry",
                                                "docname": "MAT-STE-2026-00737"},
                            fields=["creation", "owner"], order_by="creation desc", limit=5):
        print("  VER|", v)

    print("== 2) YHM 0004 stok güncel ==")
    print("BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
           WHERE item_code='YHM 0004' AND actual_qty != 0""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      qty_after_transaction, is_cancelled, creation
               FROM `tabStock Ledger Entry` WHERE item_code='YHM 0004'
               ORDER BY creation DESC LIMIT 6""", as_dict=True):
        print("  SLE|", r)

    print("== 3) BOM-YMM 0019-002 fruktoz satırı ==")
    for r in frappe.db.sql(
            """SELECT bi.rate, bi.amount, b.modified, b.modified_by FROM `tabBOM Item` bi
               JOIN `tabBOM` b ON b.name=bi.parent
               WHERE bi.parent='BOM-YMM 0019-002' AND bi.item_code='YHM 0004'""", as_dict=True):
        print("  ", r)

    print("== 4) YHM 0004'e bugün dokunan belgeler ==")
    found = False
    for dt, child in [("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Purchase Receipt", "Purchase Receipt Item"),
                      ("BOM", "BOM Item")]:
        rows = frappe.db.sql(
            f"""SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation, p.modified
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='YHM 0004' AND p.modified >= '2026-10-02 00:00:00'
                ORDER BY p.modified DESC LIMIT 20""", as_dict=True)
        for r in rows:
            found = True
            print(f"  {dt}|", r)
    if not found:
        print("  (bugün fruktoz kaydı değişmedi)")

    print("== 5) Versiyonlar (son 24h) ==")
    for dt, dn in [("Item", "YHM 0004"), ("BOM", "BOM-YMM 0019-002"),
                   ("Bin", "YHM 0004"), ("Batch", "YHM 0004-2026/6")]:
        try:
            for v in frappe.get_all("Version",
                                    filters={"ref_doctype": dt, "docname": dn,
                                             "creation": (">=", "2026-10-02 00:00:00")},
                                    fields=["creation", "owner"], order_by="creation desc", limit=5):
                print(f"  {dt}|", v)
        except Exception as e:
            print(f"  {dt}| ERR", repr(e)[:80])

    print("DONE|", frappe.utils.now())