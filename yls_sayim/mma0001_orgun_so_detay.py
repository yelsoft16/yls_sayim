import frappe


SO = "SAL-ORD-2026-00241"


def execute():
    so = frappe.get_doc("Sales Order", SO)
    print(f"SO|{so.name}|{so.transaction_date}|status={so.status}|customer={so.customer}|{so.customer_name}|docstatus={so.docstatus}")
    for r in so.items:
        print(
            f"  SO_ITEM|idx={r.idx}|item={r.item_code}|{r.item_name}|qty={r.qty}|"
            f"delivered={r.delivered_qty}|rate={r.rate}|amt={r.amount}|warehouse={r.warehouse or '-'}"
        )

    # Bu siparişe bağlı tüm DN'ler
    print("SIPARISE_BAGLI_DN")
    dns = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.status, dni.item_code, dni.qty, dni.serial_and_batch_bundle
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.against_sales_order=%(so)s
        ORDER BY dn.posting_date, dn.name
        """,
        {"so": SO},
        as_dict=True,
    )
    for r in dns:
        print(f"DN|{r.name}|{r.posting_date}|status={r.status}|item={r.item_code}|qty={r.qty}|bundle={r.serial_and_batch_bundle or '-'}")

    # ORGUN'un bu iki ürün için tüm irsaliyeleri (düzeltilmiş sorgu)
    print("ORGUN_DN_MMA")
    dns2 = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.status, dn.docstatus, dni.item_code, dni.qty,
               dni.against_sales_order AS so
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dn.customer='AO 0008-1' AND dni.item_code IN ('MMA 0001','MMA 0001-1')
        ORDER BY dn.posting_date, dn.name
        """,
        as_dict=True,
    )
    for r in dns2:
        print(f"DN|{r.name}|{r.posting_date}|status={r.status}|item={r.item_code}|qty={r.qty}|so={r.so or '-'}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")