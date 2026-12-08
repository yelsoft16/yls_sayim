import frappe


ITEM = "MMK 0016"


def execute():
    # MMK 0016 partileri ve stok
    batches = frappe.db.sql(
        """
        SELECT b.name AS batch, b.batch_qty, b.qty_to_produce, b.reference_doctype, b.reference_name,
               b.disabled, b.creation
        FROM `tabBatch` b
        WHERE b.item=%(item)s
        ORDER BY b.creation
        """,
        {"item": ITEM},
        as_dict=True,
    )
    print(f"PARTI_SAYISI|{len(batches)}")
    for b in batches:
        print(
            f"BATCH|{b.batch}|batch_qty={b.batch_qty}|qty_to_produce={b.qty_to_produce}|"
            f"ref={b.reference_doctype or '-'} {b.reference_name or '-'}|disabled={b.disabled}|created={b.creation}"
        )

    # Depo bazlı parti stok (Batch-wise Balance History yoksa SLE topla)
    print("PARTI_DEPO_STOK")
    stocks = frappe.db.sql(
        """
        SELECT sbe.batch_no, sbe.warehouse, SUM(sbe.qty) AS net
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%(item)s AND sabb.docstatus=1
        GROUP BY sbe.batch_no, sbe.warehouse
        ORDER BY sbe.batch_no, sbe.warehouse
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for s in stocks:
        print(f"STOK|{s.batch_no}|{s.warehouse}|net={s.net}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")