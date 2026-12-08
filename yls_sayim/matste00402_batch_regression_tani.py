import frappe


WORK_ORDERS = ["MFG-WO-2026-00235", "MFG-WO-2026-00237"]
ENTRIES = ["MAT-STE-2026-00400", "MAT-STE-2026-00402"]


def batch_rows(bundle_name):
    if not bundle_name:
        return []
    return frappe.db.sql(
        """
        SELECT batch_no, qty, warehouse, incoming_rate, stock_value_difference
        FROM `tabSerial and Batch Entry`
        WHERE parent=%(parent)s
        ORDER BY idx
        """,
        {"parent": bundle_name},
        as_dict=True,
    )


def execute():
    settings = frappe.get_single("Manufacturing Settings")
    print(f"AYAR|make_serial_no_batch_from_work_order={settings.make_serial_no_batch_from_work_order}")

    for wo_name in WORK_ORDERS:
        wo = frappe.get_doc("Work Order", wo_name)
        item = frappe.get_doc("Item", wo.production_item)
        batches = frappe.get_all(
            "Batch",
            filters={"item": wo.production_item},
            fields=["name", "reference_doctype", "reference_name", "qty_to_produce", "batch_qty", "disabled", "creation"],
            order_by="creation desc",
            page_length=20,
        )
        linked = [b for b in batches if b.reference_name == wo_name]
        print(
            f"WO|{wo.name}|status={wo.status}|item={wo.production_item}|qty={wo.qty}|produced={wo.produced_qty}"
            f"|batch_item={item.has_batch_no}|linked_batch_count={len(linked)}"
        )
        for b in batches:
            print(
                f"  BATCH|{b.name}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}"
                f"|planned={b.qty_to_produce}|actual={b.batch_qty}|disabled={b.disabled}|created={b.creation}"
            )

    for ste_name in ENTRIES:
        if not frappe.db.exists("Stock Entry", ste_name):
            print(f"STE|{ste_name}|BULUNAMADI")
            continue
        ste = frappe.get_doc("Stock Entry", ste_name)
        print(f"STE|{ste.name}|status={ste.docstatus}|purpose={ste.purpose}|wo={ste.work_order}|modified={ste.modified}")
        for row in ste.items:
            if row.is_finished_item:
                print(
                    f"  FG|idx={row.idx}|item={row.item_code}|qty={row.qty}|target={row.t_warehouse}"
                    f"|batch={row.batch_no or '-'}|bundle={row.serial_and_batch_bundle or '-'}"
                )
                print(f"  BUNDLE_ENTRIES|{batch_rows(row.serial_and_batch_bundle)}")

    logs = frappe.db.sql(
        """
        SELECT creation, name, method, error
        FROM `tabError Log`
        WHERE error LIKE %(error)s
        ORDER BY creation DESC
        LIMIT 10
        """,
        {"error": "%MFG-WO-2026-00237%"},
        as_dict=True,
    )
    print(f"ERROR_LOG_SAYISI|{len(logs)}")
    for log in logs:
        print(f"LOG|{log.creation}|{log.name}|{log.method or '-'}|{' '.join((log.error or '').split())[-700:]}")
    print("TANI_TAMAMLANDI|Salt-okuma; hiçbir kayıt değişmedi.")
