import frappe


BATCH = "MMŞ 0001-2026/210 CK"
ITEM = "MMŞ 0001"


def execute():
    rows = frappe.db.sql(
        """
        SELECT dn.posting_date, dn.name, dn.customer, dn.customer_name, dni.against_sales_order AS so,
               sbe.qty AS batch_qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        JOIN `tabDelivery Note Item` dni ON dni.serial_and_batch_bundle=sabb.name
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE sbe.batch_no=%(batch)s AND sabb.docstatus=1 AND sabb.voucher_type='Delivery Note'
        ORDER BY dn.posting_date, dn.name
        """,
        {"batch": BATCH},
        as_dict=True,
    )
    print(f"IRSALIYE_SAYISI|{len(rows)}")
    total = 0.0
    for r in rows:
        total += float(abs(r.batch_qty))
        print(
            f"DN|{r.posting_date}|{r.name}|{r.customer}|{r.customer_name}|"
            f"batch_qty={abs(r.batch_qty)}|so={r.so or '-'}"
        )
    print(f"TOPLAM|{total}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")