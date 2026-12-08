import frappe


BATCH = "MMŞ 0001-2026/209 CK"
ITEM = "MMŞ 0001"


def execute():
    batch = frappe.get_doc("Batch", BATCH)
    print(
        f"PARTI|{batch.name}|item={batch.item}|uretildi={batch.batch_qty}|"
        f"ref={batch.reference_doctype or '-'} {batch.reference_name or '-'}|"
        f"created={batch.creation}"
    )

    entries = frappe.db.sql(
        """
        SELECT
            sabb.name AS bundle,
            sabb.type_of_transaction,
            sabb.voucher_type,
            sabb.voucher_no,
            sabb.creation AS bundle_creation,
            sabe.warehouse,
            sabe.qty,
            sabe.is_outward,
            sabe.incoming_rate,
            sabe.stock_value_difference
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(batch)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"batch": BATCH},
        as_dict=True,
    )

    stock_entries = {}
    dns = {}
    sis = {}
    others = []

    for row in entries:
        ref = f"{row.voucher_type}|{row.voucher_no}"
        if row.voucher_type == "Stock Entry":
            stock_entries[ref] = row
        elif row.voucher_type == "Delivery Note":
            dns[ref] = row
        elif row.voucher_type == "Sales Invoice":
            sis[ref] = row
        else:
            others.append(row)

    print("PARTI_HAREKETLERI")
    for row in entries:
        print(
            f"MOV|bundle_created={row.bundle_creation}|{row.type_of_transaction}|"
            f"{row.voucher_type}|{row.voucher_no}|depo={row.warehouse}|qty={row.qty}|"
            f"outward={row.is_outward}|rate={row.incoming_rate}|value={row.stock_value_difference}"
        )

    print("STOK_FISLERI")
    for row in stock_entries.values():
        se = frappe.db.get_value(
            "Stock Entry", row.voucher_no,
            ["name", "docstatus", "purpose", "work_order", "posting_date", "posting_time"],
            as_dict=True,
        )
        print(f"SE|{se}")

    print("SEVK_IRSALIYELERI")
    for row in dns.values():
        dn = frappe.get_doc("Delivery Note", row.voucher_no)
        line = next((d for d in dn.items if d.item_code == ITEM), None)
        print(
            f"DN|{dn.name}|status={dn.docstatus}|date={dn.posting_date}|customer={dn.customer}|"
            f"customer_name={dn.customer_name}|status_text={dn.status}|"
            f"qty={line.qty if line else '-'}|uom={line.uom if line else '-'}|"
            f"amount={line.amount if line else '-'}|against_so={line.against_sales_order if line else '-'}"
        )

    print("SATIS_FATURALARI")
    for row in sis.values():
        si = frappe.get_doc("Sales Invoice", row.voucher_no)
        line = next((d for d in si.items if d.item_code == ITEM), None)
        print(
            f"SI|{si.name}|status={si.docstatus}|date={si.posting_date}|customer={si.customer}|"
            f"customer_name={si.customer_name}|status_text={si.status}|"
            f"qty={line.qty if line else '-'}|uom={line.uom if line else '-'}|"
            f"amount={line.amount if line else '-'}|dn_detail={line.delivery_note if line else '-'}"
        )

    print("DIGER_VOUCHERLAR")
    for row in others:
        print(f"OTHER|{row}")

    current = frappe.db.sql(
        """
        SELECT warehouse, qty, stock_value, valuation_rate
        FROM `tabBatch-wise Balance History`
        WHERE item_code=%(item)s AND batch_no=%(batch)s
        ORDER BY warehouse
        """,
        {"item": ITEM, "batch": BATCH},
        as_dict=True,
    ) if frappe.db.exists("DocType", "Batch-wise Balance History") else []
    print(f"ANLIK_PARTI_BAKIYESI|{current}")
    print("RAPOR_TAMAMLANDI|Salt-okuma; hiçbir kayıt değişmedi.")
