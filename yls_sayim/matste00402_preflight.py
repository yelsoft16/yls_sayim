import frappe
from frappe.utils import flt


def execute():
    ste = frappe.get_doc("Stock Entry", "MAT-STE-2026-00402")
    print(f"BELGE|status={ste.docstatus}|purpose={ste.purpose}|wo={ste.work_order}|date={ste.posting_date} {ste.posting_time}")
    print("SATIRLAR")
    for r in ste.items:
        item = frappe.db.get_value("Item", r.item_code, ["disabled", "end_of_life", "has_batch_no", "allow_zero_valuation_rate"], as_dict=True)
        bin_data = frappe.db.get_value("Bin", {"item_code": r.item_code, "warehouse": r.s_warehouse}, ["actual_qty", "stock_value", "valuation_rate"], as_dict=True) if r.s_warehouse else None
        print(
            f"{r.idx}|item={r.item_code}|qty={r.qty}|source={r.s_warehouse or '-'}|target={r.t_warehouse or '-'}"
            f"|rate={r.basic_rate}|zero={r.allow_zero_valuation_rate}|fg={r.is_finished_item}"
            f"|item_disabled={item.disabled}|eol={item.end_of_life or '-'}|batch_item={item.has_batch_no}"
            f"|bin={bin_data}"
        )

    wo = frappe.get_doc("Work Order", ste.work_order)
    fg = next(r for r in ste.items if r.is_finished_item)
    print(f"WO|{wo.name}|status={wo.status}|item={wo.production_item}|qty={wo.qty}|produced={wo.produced_qty}")
    print(f"FG|{fg.item_code}|qty={fg.qty}|warehouse={fg.t_warehouse}|bundle={fg.serial_and_batch_bundle or '-'}")
    print("BATCH_ADAYI")
    candidates = frappe.get_all(
        "Batch", filters={"item": fg.item_code},
        fields=["name", "reference_doctype", "reference_name", "qty_to_produce", "batch_qty", "disabled", "creation"],
        order_by="creation desc", page_length=5,
    )
    for b in candidates: print(b)
    print("TANI_TAMAMLANDI|Salt-okuma; submit veya değişiklik yapılmadı.")
