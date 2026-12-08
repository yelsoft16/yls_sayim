import frappe


def execute():
    print("URUN_ADAYLARI")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, has_batch_no,
               allow_zero_valuation_rate, valuation_rate, disabled
        FROM `tabItem`
        WHERE name LIKE %(like)s OR item_name LIKE %(gliserin)s
        ORDER BY name
        """,
        {"like": "%YHM%0032%", "gliserin": "%GLİSER%"},
        as_dict=True,
    )
    for i in items:
        print(i)
        print("  BIN:")
        for b in frappe.get_all("Bin", filters={"item_code": i.name}, fields=["warehouse", "actual_qty", "stock_value", "valuation_rate"]):
            print(f"  {b.warehouse}|qty={b.actual_qty}|value={b.stock_value}|rate={b.valuation_rate}")
        print("  PURCHASE_INVOICE:")
        pi = frappe.db.sql(
            """
            SELECT p.name, p.posting_date, p.supplier, r.qty, r.rate, r.amount, r.warehouse
            FROM `tabPurchase Invoice` p
            JOIN `tabPurchase Invoice Item` r ON r.parent=p.name
            WHERE p.docstatus=1 AND r.item_code=%s
            ORDER BY p.posting_date, p.posting_time, p.name
            """, (i.name,), as_dict=True)
        for r in pi:
            print(f"  {r.name}|{r.posting_date}|{r.supplier}|qty={r.qty}|rate={r.rate}|amount={r.amount}|wh={r.warehouse}")
        print("  PURCHASE_RECEIPT:")
        pr = frappe.db.sql(
            """
            SELECT p.name, p.posting_date, p.supplier, r.qty, r.rate, r.amount, r.warehouse
            FROM `tabPurchase Receipt` p
            JOIN `tabPurchase Receipt Item` r ON r.parent=p.name
            WHERE p.docstatus=1 AND r.item_code=%s
            ORDER BY p.posting_date, p.posting_time, p.name
            """, (i.name,), as_dict=True)
        for r in pr:
            print(f"  {r.name}|{r.posting_date}|{r.supplier}|qty={r.qty}|rate={r.rate}|amount={r.amount}|wh={r.warehouse}")
        print("  LAST_SLE:")
        sle = frappe.db.sql(
            """
            SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
                   incoming_rate, outgoing_rate, valuation_rate, stock_value_difference
            FROM `tabStock Ledger Entry`
            WHERE item_code=%s
            ORDER BY posting_datetime DESC, creation DESC LIMIT 20
            """, (i.name,), as_dict=True)
        for r in sle:
            print(f"  {r.posting_date} {r.posting_time}|{r.voucher_type} {r.voucher_no}|{r.warehouse}|qty={r.actual_qty}|in={r.incoming_rate}|out={r.outgoing_rate}|rate={r.valuation_rate}|diff={r.stock_value_difference}")

    print("SON_STOK_FISLERI")
    docs = frappe.get_all("Stock Entry", fields=["name", "docstatus", "purpose", "posting_date", "posting_time", "modified"], order_by="creation desc", page_length=15)
    for d in docs:
        print(f"{d.name}|status={d.docstatus}|{d.purpose}|post={d.posting_date} {d.posting_time}|modified={d.modified}")
