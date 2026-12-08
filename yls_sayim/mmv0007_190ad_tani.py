import frappe


def execute():
    item_code = None
    for code in ("MMV 0007", "MMV 007"):
        if frappe.db.exists("Item", code):
            item_code = code
            break
    print(f"URUN|{item_code or 'BULUNAMADI'}")

    # "190 AD" geçen tüm partiler (item filtresiz, isimde AD geçebileceği için)
    batches = frappe.get_all(
        "Batch",
        filters={"name": ["like", "%190 AD%"]},
        fields=["name", "item", "batch_qty", "qty_to_produce", "produced_qty", "reference_doctype", "reference_name", "disabled", "creation"],
        order_by="creation desc",
    )
    print(f"PARTI_SAYISI|{len(batches)}")
    for b in batches:
        print(
            f"PARTI|{b.name}|item={b.item}|batch_qty={b.batch_qty}|qty_to_produce={b.qty_to_produce}|"
            f"produced_qty={b.produced_qty}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}"
        )

    if item_code:
        item_batches = frappe.get_all(
            "Batch",
            filters={"item": item_code, "name": ["like", "%190%"]},
            fields=["name", "batch_qty", "reference_name"],
            order_by="creation desc",
        )
        print(f"URUN_190_PARTILERI|{[(b.name, b.batch_qty, b.reference_name) for b in item_batches]}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
