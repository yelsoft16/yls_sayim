import frappe


def execute():
    item_code = None
    for code in ("MME 0003", "MME 003", "MME0003"):
        if frappe.db.exists("Item", code):
            item_code = code
            break

    print(f"URUN|{item_code or 'BULUNAMADI'}")

    if item_code:
        batches = frappe.get_all(
            "Batch",
            filters={"item": item_code, "name": ["like", "%173/2%"]},
            fields=["name", "item", "batch_qty", "qty_to_produce", "produced_qty", "reference_doctype", "reference_name", "disabled", "creation"],
            order_by="creation desc",
        )
        print(f"PARTI_SAYISI|{len(batches)}")
        for b in batches:
            print(
                f"PARTI|{b.name}|batch_qty={b.batch_qty}|qty_to_produce={b.qty_to_produce}|"
                f"produced_qty={b.produced_qty}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}|"
                f"disabled={b.disabled}|created={b.creation}"
            )

    # Ayrıca isimde 173/2 geçen tüm partiler (item filtresi olmadan)
    any_batch = frappe.get_all(
        "Batch",
        filters={"name": ["like", "%173/2%"]},
        fields=["name", "item", "batch_qty", "qty_to_produce", "produced_qty", "reference_doctype", "reference_name", "disabled", "creation"],
        order_by="creation desc",
    )
    print(f"TUM_173_2_SAYISI|{len(any_batch)}")
    for b in any_batch:
        print(
            f"ANYBATCH|{b.name}|item={b.item}|batch_qty={b.batch_qty}|qty_to_produce={b.qty_to_produce}|"
            f"produced_qty={b.produced_qty}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}"
        )

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
