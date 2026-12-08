import frappe
from collections import defaultdict


ITEM = "MMA 0001-1"


def execute():
    batches = frappe.get_all(
        "Batch",
        filters={"item": ITEM, "name": ["like", "%238%"]},
        fields=["name", "batch_qty", "reference_doctype", "reference_name", "disabled", "creation"],
        order_by="creation",
    )
    print(f"238_BATCH|{len(batches)}")
    for b in batches:
        print(f"B|{b.name}|qty={b.batch_qty}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")