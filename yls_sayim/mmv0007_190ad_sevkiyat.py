import frappe


BATCH = "MMV 0007-2026/190 AD"
ITEM = "MMV 0007"


def execute():
    batch = frappe.get_doc("Batch", BATCH)
    print(
        f"PARTI|{batch.name}|item={batch.item}|batch_qty={batch.batch_qty}|"
        f"ref={batch.reference_doctype or '-'} {batch.reference_name or '-'}|created={batch.creation}"
    )

    se_name = batch.reference_name
    if se_name and frappe.db.exists("Stock Entry", se_name):
        se = frappe.get_doc("Stock Entry", se_name)
        print(f"SE|{se.name}|status={se.docstatus}|purpose={se.purpose}|wo={se.work_order or '-'}|date={se.posting_date} {se.posting_time}")
        for row in se.items:
            if row.item_code == ITEM:
                print(
                    f"SE_ROW|idx={row.idx}|item={row.item_code}|qty={row.qty}|target={row.t_warehouse or '-'}|"
                    f"batch={row.batch_no or '-'}|bundle={row.serial_and_batch_bundle or '-'}"
                )

    moves = frappe.db.sql(
        """
        SELECT sabb.type_of_transaction, sabb.voucher_type, sabb.voucher_no,
               sabb.creation AS bundle_creation, sabe.warehouse, sabe.qty, sabe.is_outward
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(batch)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"batch": BATCH},
        as_dict=True,
    )
    print(f"HAREKET_SAYISI|{len(moves)}")
    for m in moves:
        if m.is_outward and m.voucher_type == "Delivery Note":
            dn = frappe.get_doc("Delivery Note", m.voucher_no)
            line = next((d for d in dn.items if d.item_code == ITEM), None)
            print(
                f"SEVK|{m.voucher_no}|date={dn.posting_date}|musteri_kodu={dn.customer}|"
                f"musteri={dn.customer_name}|adet={-m.qty}|uom={line.uom if line else '-'}|"
                f"siparis={line.against_sales_order if line else '-'}"
            )
        elif m.is_outward and m.voucher_type == "Stock Entry":
            se = frappe.db.get_value("Stock Entry", m.voucher_no, ["purpose", "work_order", "posting_date"], as_dict=True)
            print(f"DIGER|{m.voucher_no}|tip=Stock Entry|tarih={se.posting_date}|purpose={se.purpose}|wo={se.work_order or '-'}|adet={-m.qty}|depo={m.warehouse}")
        elif m.is_outward:
            print(f"DIGER|{m.voucher_no}|tip={m.voucher_type}|adet={-m.qty}|depo={m.warehouse}")
        else:
            print(f"URETIM_GIRIS|{m.voucher_no}|depo={m.warehouse}|adet={m.qty}")

    inward = sum(m.qty for m in moves if not m.is_outward)
    outward = sum(-m.qty for m in moves if m.is_outward)
    print(f"OZET|giris={inward}|cikis={outward}|kalan={inward-outward}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
