import frappe


def execute():
    ste = frappe.get_doc("Stock Entry", "MAT-STE-2026-00402")
    wo = frappe.get_doc("Work Order", "MFG-WO-2026-00237")
    fg = next(row for row in ste.items if row.is_finished_item)
    batch = frappe.get_doc("Batch", "MMŞ 0001-2026/225 CK")

    print(f"STE|status={ste.docstatus}|wo={ste.work_order}|fg={fg.item_code}|qty={fg.qty}|bundle={fg.serial_and_batch_bundle or '-'}|batch_field={fg.batch_no or '-'}")
    print(f"WO|status={wo.status}|item={wo.production_item}|qty={wo.qty}|produced={wo.produced_qty}")
    print(f"BATCH|name={batch.name}|item={batch.item}|ref_doctype={batch.reference_doctype or '-'}|ref_name={batch.reference_name or '-'}|qty_to_produce={batch.qty_to_produce}|batch_qty={batch.batch_qty}|disabled={batch.disabled}")
    fields = frappe.get_meta("Batch").get("fields")
    for df in fields:
        if df.fieldname in ("reference_doctype", "reference_name", "qty_to_produce", "batch_id"):
            print(f"FIELD|{df.fieldname}|label={df.label}|type={df.fieldtype}|read_only={df.read_only}|hidden={df.hidden}|options={df.options or '-'}")

    linked = frappe.get_all(
        "Batch",
        filters={"reference_name": wo.name, "item": fg.item_code},
        fields=["name", "qty_to_produce", "batch_qty", "disabled"],
    )
    print(f"WO_LINKED_BATCHES|{linked}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
