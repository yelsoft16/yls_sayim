import frappe


def execute():
    print("MMA_0001_SIPARIS_SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT so.name, so.customer, so.customer_name, so.transaction_date, so.status, so.docstatus,
               soi.qty, soi.delivered_qty, soi.rate, soi.amount
        FROM `tabSales Order Item` soi
        JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.item_code='MMA 0001'
        ORDER BY so.transaction_date, so.name
        """,
        as_dict=True,
    )
    tot = 0.0
    for r in rows:
        tot += float(r.qty)
        print(
            f"SO|{r.name}|{r.transaction_date}|{r.customer}|{r.customer_name}|"
            f"status={r.status}|docstatus={r.docstatus}|qty={r.qty}|teslim={r.delivered_qty}"
        )
    print(f"MMA_0001_TOPLAM_SIPARIS_ADET|{tot}|siparis_sayisi|{len(set(r.name for r in rows))}")

    print("MMA_0001_1_SIPARIS_SATIRLARI")
    rows2 = frappe.db.sql(
        """
        SELECT so.name, so.customer, so.customer_name, so.transaction_date, so.status, so.docstatus,
               soi.qty, soi.delivered_qty
        FROM `tabSales Order Item` soi
        JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.item_code='MMA 0001-1'
        ORDER BY so.transaction_date, so.name
        """,
        as_dict=True,
    )
    for r in rows2:
        print(
            f"SO|{r.name}|{r.transaction_date}|{r.customer}|{r.customer_name}|"
            f"status={r.status}|docstatus={r.docstatus}|qty={r.qty}|teslim={r.delivered_qty}"
        )
    print(f"MMA_0001_1_TOPLAM|{sum(float(r.qty) for r in rows2)}|siparis_sayisi|{len(set(r.name for r in rows2))}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")