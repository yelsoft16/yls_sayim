import frappe


def entries(bundle):
    if not bundle:
        return []
    return [x.as_dict() for x in frappe.get_all(
        "Serial and Batch Entry",
        filters={"parent": bundle},
        fields=["idx", "batch_no", "serial_no", "qty", "incoming_rate", "stock_value_difference"],
        order_by="idx",
    )]


def execute():
    ste_name = "MAT-STE-2026-00400"
    wo_name = "MFG-WO-2026-00235"
    ste = frappe.get_doc("Stock Entry", ste_name)
    wo = frappe.get_doc("Work Order", wo_name)
    print(f"STOCK_ENTRY|{ste.name}|status={ste.docstatus}|purpose={ste.purpose}|wo={ste.work_order}|modified={ste.modified}")
    print(f"WORK_ORDER|{wo.name}|status={wo.docstatus}|status_text={wo.status}|item={wo.production_item}|qty={wo.qty}|produced={wo.produced_qty}|bom={wo.bom_no}")
    print("WORK_ORDER_FG_BUNDLELERI")
    for key, value in wo.as_dict().items():
        if "batch" in key.lower() or "serial" in key.lower() or "bundle" in key.lower():
            print(f"{key}|{value}")
    print("STE_SATIR_BUNDLELERI")
    for r in ste.items:
        print(f"idx={r.idx}|item={r.item_code}|out={bool(r.s_warehouse)}|in={bool(r.t_warehouse)}|fg={r.is_finished_item}|qty={r.qty}|batch={r.batch_no or '-'}|bundle={r.serial_and_batch_bundle or '-'}|rate={r.basic_rate}|zero={r.allow_zero_valuation_rate}")
        if r.serial_and_batch_bundle:
            print(f"  ENTRIES|{entries(r.serial_and_batch_bundle)}")
    print("WOYA_BAGLI_STOCK_ENTRYLER")
    docs = frappe.get_all("Stock Entry", filters={"work_order": wo_name}, fields=["name", "docstatus", "purpose", "posting_date", "posting_time", "modified"], order_by="creation")
    for d in docs:
        print(f"{d.name}|status={d.docstatus}|{d.purpose}|{d.posting_date} {d.posting_time}|modified={d.modified}")
    print("TANI_TAMAMLANDI|Salt-okuma; belge, iş emri veya parti kaydı değişmedi.")
