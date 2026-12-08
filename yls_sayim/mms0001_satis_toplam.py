import frappe
from collections import defaultdict


ITEM = "MMŞ 0001"


def execute():
    if not frappe.db.exists("Item", ITEM):
        print("URUN|YOK")
        return
    name = frappe.db.get_value("Item", ITEM, "item_name")
    print(f"URUN|{ITEM}|{name}")

    rows = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dni.qty, dni.uom
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus=1
        ORDER BY dn.posting_date
        """,
        {"item": ITEM},
        as_dict=True,
    )
    total = sum(float(r.qty) for r in rows)
    print(f"IRSAliYE_BELGESI|{len(set(r.name for r in rows))}")
    print(f"SATIS_TOPLAM_ADET|{total}")

    by_month = defaultdict(float)
    for r in rows:
        by_month[str(r.posting_date)[:7]] += float(r.qty)
    for m in sorted(by_month):
        print(f"AY|{m}|adet={by_month[m]}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")