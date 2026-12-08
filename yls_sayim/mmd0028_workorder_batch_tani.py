import frappe


def execute():
    wo_name = "MFG-WO-2026-00235"
    item_code = "MMD 0028"
    wo = frappe.get_doc("Work Order", wo_name)
    item = frappe.get_doc("Item", item_code)
    settings = frappe.get_single("Manufacturing Settings")
    print(f"WO|{wo.name}|status={wo.status}|docstatus={wo.docstatus}|item={wo.production_item}|qty={wo.qty}|produced={wo.produced_qty}|wip={wo.wip_warehouse}|fg={wo.fg_warehouse}|bom={wo.bom_no}|owner={wo.owner}|creation={wo.creation}")
    print(f"ITEM|{item.name}|batch={item.has_batch_no}|create_new_batch={item.create_new_batch}|series={item.batch_number_series or '-'}|valuation={item.valuation_method or '-'}")
    print(f"SETTINGS|make_serial_no_batch_from_work_order={settings.make_serial_no_batch_from_work_order}|material_consumption={settings.material_consumption}")

    print("BU_IS_EMRINE_BAGLI_PARTILER")
    current = frappe.get_all("Batch", filters={"reference_name": wo_name}, fields=["name", "item", "batch_id", "batch_qty", "manufacturing_date", "expiry_date", "reference_doctype", "reference_name", "disabled", "use_batchwise_valuation"], order_by="creation")
    for b in current: print(b)

    print("AYNI_URUN_SON_PARTILER")
    batches = frappe.get_all("Batch", filters={"item": item_code}, fields=["name", "batch_id", "batch_qty", "manufacturing_date", "expiry_date", "reference_doctype", "reference_name", "disabled", "use_batchwise_valuation", "creation"], order_by="creation desc", page_length=20)
    for b in batches: print(b)

    print("ONCEKI_IS_EMRI_URETIM_ORNEKLERI")
    examples = frappe.db.sql(
        """
        SELECT wo.name AS work_order, wo.qty AS wo_qty, wo.status, se.name AS stock_entry,
               se.posting_date, se.posting_time, sed.qty, sed.batch_no, sed.serial_and_batch_bundle
        FROM `tabWork Order` wo
        JOIN `tabStock Entry` se ON se.work_order=wo.name AND se.docstatus=1 AND se.purpose='Manufacture'
        JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE wo.production_item=%s AND sed.is_finished_item=1
        ORDER BY se.posting_date DESC, se.posting_time DESC, se.creation DESC
        LIMIT 20
        """, (item_code,), as_dict=True)
    for e in examples:
        print(e)
        if e.serial_and_batch_bundle:
            entries = frappe.get_all("Serial and Batch Entry", filters={"parent": e.serial_and_batch_bundle}, fields=["batch_no", "qty", "incoming_rate", "stock_value_difference"], order_by="idx")
            print(f"  BUNDLE_ENTRIES|{[x.as_dict() for x in entries]}")

    print("BATCH_NAMING_SERIES")
    series = frappe.get_all("Naming Series", filters={"document_type": "Batch"}, fields=["name", "prefix", "current"], page_length=100)
    for s in series: print(s)
    print("TANI_TAMAMLANDI|Salt-okuma; hiçbir parti/iş emri/fiş değişmedi.")
