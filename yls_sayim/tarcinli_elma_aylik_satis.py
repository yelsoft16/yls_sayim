import frappe
from collections import defaultdict


ITEMS = ["MMD 0006", "MME 0006"]


def execute():
    for item in ITEMS:
        name = frappe.db.get_value("Item", item, "item_name")
        print(f"URUN|{item}|{name}")

        rows = frappe.db.sql(
            """
            SELECT DATE_FORMAT(dn.posting_date, '%%Y-%%m') AS ay, dni.qty, dni.uom
            FROM `tabDelivery Note Item` dni
            JOIN `tabDelivery Note` dn ON dn.name=dni.parent
            WHERE dni.item_code=%(item)s AND dn.docstatus=1
            ORDER BY dn.posting_date
            """,
            {"item": item},
            as_dict=True,
        )
        by_month = defaultdict(float)
        for r in rows:
            by_month[r.ay] += float(r.qty)
        print("AYLIK_SEVKIYAT")
        for m in sorted(by_month):
            print(f"AY|{m}|adet={by_month[m]}")
        print(f"TOPLAM|adet={sum(by_month.values())}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")