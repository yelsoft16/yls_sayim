import frappe
from collections import defaultdict


ITEM = "MMŞ 0001"


def execute():
    rows = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer, dn.customer_name, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus=1
        ORDER BY dn.posting_date, dn.creation, dn.name
        """,
        {"item": ITEM},
        as_dict=True,
    )
    print(f"BELGE_SAYISI|{len(set(r.name for r in rows))}")
    for r in rows:
        print(
            f"SEVK|{r.posting_date}|{r.name}|{r.customer}|{r.customer_name}|adet={r.qty}"
        )
    by_customer = defaultdict(float)
    for r in rows:
        by_customer[f"{r.customer}|{r.customer_name}"] += float(r.qty)
    print("MUSTERI_BAZLI")
    for k, v in sorted(by_customer.items(), key=lambda x: -x[1]):
        kod, ad = k.split("|", 1)
        print(f"TOPLAM|{kod}|{ad}|adet={v}")
    print(f"GENEL|adet={sum(by_customer.values())}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")