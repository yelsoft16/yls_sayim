import frappe
from frappe.utils import getdate


def execute():
    batches = frappe.db.sql(
        """
        SELECT b.name, b.item, b.expiry_date, b.manufacturing_date, b.disabled,
               b.batch_qty, b.creation, i.shelf_life_in_days, i.item_name
        FROM `tabBatch` b
        LEFT JOIN `tabItem` i ON i.name=b.item
        WHERE b.name LIKE %(p)s OR b.name LIKE %(p2)s
        ORDER BY b.creation DESC
        """,
        {"p": "%238 S%", "p2": "MM%0001%238%"},
        as_dict=True,
    )
    print(f"BATCH_SAYISI|{len(batches)}")
    for b in batches:
        expired = bool(b.expiry_date and getdate(b.expiry_date) < getdate())
        print(
            f"BATCH|{b.name}|item={b.item}|{b.item_name}|expiry={b.expiry_date or '-'}|"
            f"mfgy={b.manufacturing_date or '-'}|shelf_life={b.shelf_life_in_days}|"
            f"disabled={b.disabled}|qty={b.batch_qty}|expired={expired}"
        )
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")