import frappe


BATCH = "MME 0003-2026/173/2"
ITEM = "MME 0003"


def execute():
    batch = frappe.get_doc("Batch", BATCH)
    print(
        f"PARTI|{batch.name}|item={batch.item}|batch_qty={batch.batch_qty}|"
        f"produced_qty={batch.produced_qty}|ref={batch.reference_doctype or '-'} {batch.reference_name or '-'}"
    )

    # Üretim belgesi ve çıktı satırı
    se_name = batch.reference_name
    if se_name and frappe.db.exists("Stock Entry", se_name):
        se = frappe.get_doc("Stock Entry", se_name)
        print(f"SE|{se.name}|status={se.docstatus}|purpose={se.purpose}|wo={se.work_order or '-'}|date={se.posting_date} {se.posting_time}")
        for row in se.items:
            if row.item_code == ITEM:
                print(
                    f"SE_ROW|idx={row.idx}|item={row.item_code}|qty={row.qty}|"
                    f"source={row.s_warehouse or '-'}|target={row.t_warehouse or '-'}|"
                    f"batch={row.batch_no or '-'}|bundle={row.serial_and_batch_bundle or '-'}"
                )

    # SABB hareketleri (bu partiden)
    moves = frappe.db.sql(
        """
        SELECT sabb.name AS bundle, sabb.type_of_transaction, sabb.voucher_type, sabb.voucher_no,
               sabb.creation AS bundle_creation, sabe.warehouse, sabe.qty, sabe.is_outward
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(batch)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"batch": BATCH},
        as_dict=True,
    )
    print(f"PARTI_HAREKET_SAYISI|{len(moves)}")
    for m in moves:
        print(
            f"MOV|{m.bundle_creation}|{m.type_of_transaction}|{m.voucher_type}|{m.voucher_no}|"
            f"depo={m.warehouse}|qty={m.qty}|outward={m.is_outward}"
        )

    inward_total = sum(m.qty for m in moves if not m.is_outward)
    outward_total = sum(-m.qty for m in moves if m.is_outward)
    print(f"OZET|giris_toplam={inward_total}|cikis_toplam={outward_total}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
