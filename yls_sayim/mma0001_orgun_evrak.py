import frappe


CUSTOMER = "AO 0008-1"
ITEMS = ["MMA 0001", "MMA 0001-1"]


def execute():
    # ORGUN siparişleri (MMA 0001 / MMA 0001-1)
    print("ORGUN_SATIS_SIPARISLERI")
    so = frappe.db.sql(
        """
        SELECT so.name, so.transaction_date, so.status, so.docstatus, so.customer,
               soi.item_code, soi.qty, soi.delivered_qty, soi.rate, soi.amount
        FROM `tabSales Order Item` soi
        JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE so.customer=%(cust)s AND soi.item_code IN %(items)s
        ORDER BY so.transaction_date, so.name
        """,
        {"cust": CUSTOMER, "items": tuple(ITEMS)},
        as_dict=True,
    )
    for r in so:
        print(
            f"SO|{r.name}|{r.transaction_date}|status={r.status}|docstatus={r.docstatus}|"
            f"item={r.item_code}|qty={r.qty}|teslim={r.delivered_qty}|rate={r.rate}|amt={r.amount}"
        )

    # ORGUN sevk irsaliyeleri
    print("ORGUN_SEVK")
    dn = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.status, dn.docstatus, dni.item_code, dni.qty,
               dni.delivered_qty, dni.against_sales_order
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dn.customer=%(cust)s AND dni.item_code IN %(items)s
        ORDER BY dn.posting_date, dn.name
        """,
        {"cust": CUSTOMER, "items": tuple(ITEMS)},
        as_dict=True,
    )
    for r in dn:
        print(
            f"DN|{r.name}|{r.posting_date}|status={r.status}|docstatus={r.docstatus}|"
            f"item={r.item_code}|qty={r.qty}|so={r.against_sales_order or '-'}"
        )

    # İki ürünün stok durumu
    print("STOK_DURUMU")
    for it in ITEMS:
        bins = frappe.get_all("Bin", filters={"item_code": it}, fields=["warehouse", "actual_qty", "reserved_qty"])
        for b in bins:
            print(f"BIN|{it}|{b.warehouse}|actual={b.actual_qty}|reserved={b.reserved_qty}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")