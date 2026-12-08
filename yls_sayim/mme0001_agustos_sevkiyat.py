import frappe
from collections import defaultdict


ITEM = "MME 0001"


def execute():
    if not frappe.db.exists("Item", ITEM):
        print("URUN|BULUNAMADI")
        return
    item_name = frappe.db.get_value("Item", ITEM, "item_name")
    print(f"URUN|{ITEM}|{item_name}")

    rows = frappe.db.sql(
        """
        SELECT dn.name AS dn, dn.posting_date, dn.customer, dn.customer_name, dni.qty, dni.uom,
               dni.against_sales_order AS so, dni.batch_no AS batch
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus=1
          AND dn.posting_date BETWEEN '2026-08-01' AND '2026-08-31'
        ORDER BY dn.posting_date, dn.posting_time, dn.creation, dn.name, dni.idx
        """,
        {"item": ITEM},
        as_dict=True,
    )
    print(f"SATIR_SAYISI|{len(rows)}")
    for r in rows:
        print(
            f"SEVK|{r.dn}|{r.posting_date}|{r.customer}|{r.customer_name}|"
            f"adet={r.qty}|uom={r.uom}|batch={r.batch or '-'}|so={r.so or '-'}"
        )

    by_customer = defaultdict(float)
    for r in rows:
        by_customer[f"{r.customer} - {r.customer_name}"] += float(r.qty)
    print("MUSTERI_BAZLI")
    for k, v in sorted(by_customer.items(), key=lambda x: -x[1]):
        print(f"TOPLAM|{k}|adet={v}")
    print(f"GENEL_TOPLAM|adet={sum(by_customer.values())}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
