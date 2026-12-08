import frappe
from frappe.utils import flt

STE_NAME = "MAT-STE-2026-00400"
WORK_ORDER = "MFG-WO-2026-00235"
FINISHED_ITEM = "MMD 0028"
BATCH_NAME = "MMD 0028-2026/225"
EXPECTED_QTY = 90.0


def execute():
    ste = frappe.get_doc("Stock Entry", STE_NAME)
    if ste.docstatus == 1:
        print(f"SONUC|ZATEN_ONAYLI|{STE_NAME}")
        return
    if ste.docstatus != 0 or ste.purpose != "Manufacture" or ste.work_order != WORK_ORDER:
        raise frappe.ValidationError("Stok hareketi kapsam/durum doğrulaması başarısız; işlem durduruldu.")

    wo = frappe.get_doc("Work Order", WORK_ORDER)
    if wo.docstatus != 1 or wo.status != "In Process" or wo.production_item != FINISHED_ITEM or flt(wo.qty) != EXPECTED_QTY:
        raise frappe.ValidationError("İş emri kapsam/durum doğrulaması başarısız; işlem durduruldu.")

    batch = frappe.get_doc("Batch", BATCH_NAME)
    if batch.item != FINISHED_ITEM or batch.disabled or batch.reference_name or batch.reference_doctype:
        raise frappe.ValidationError("Seçilen parti mamül/bağlantı durumu bakımından uygun değil; işlem durduruldu.")

    fg_rows = [r for r in ste.items if r.is_finished_item]
    if len(fg_rows) != 1:
        raise frappe.ValidationError("Tek mamül satırı bekleniyordu; işlem durduruldu.")
    fg = fg_rows[0]
    if fg.item_code != FINISHED_ITEM or flt(fg.qty) != EXPECTED_QTY or fg.s_warehouse or not fg.t_warehouse:
        raise frappe.ValidationError("Mamül satırı kapsamı değişmiş; işlem durduruldu.")

    # The batch was auto-created while the draft attempted validation, but lacked its
    # mandatory Work Order link. Link that existing, unused batch to its matching WO.
    batch.db_set("reference_doctype", "Work Order", update_modified=False)
    batch.db_set("reference_name", WORK_ORDER, update_modified=False)
    batch.db_set("qty_to_produce", EXPECTED_QTY, update_modified=False)
    batch.reload()

    bundle = frappe.get_doc({
        "doctype": "Serial and Batch Bundle",
        "voucher_type": "Stock Entry",
        "voucher_no": STE_NAME,
        "item_code": FINISHED_ITEM,
        "warehouse": fg.t_warehouse,
        "type_of_transaction": "Inward",
        "posting_date": ste.posting_date,
        "posting_time": ste.posting_time,
        "has_batch_no": 1,
        "entries": [{"batch_no": BATCH_NAME, "warehouse": fg.t_warehouse, "qty": EXPECTED_QTY}],
    })
    bundle.insert(ignore_permissions=True)
    fg.serial_and_batch_bundle = bundle.name
    fg.use_serial_batch_fields = 0
    fg.batch_no = None
    ste.save(ignore_permissions=True)

    try:
        ste.submit()
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise

    ste = frappe.get_doc("Stock Entry", STE_NAME)
    fg = next(r for r in ste.items if r.is_finished_item)
    batch = frappe.get_doc("Batch", BATCH_NAME)
    b_entries = frappe.get_all("Serial and Batch Entry", filters={"parent": fg.serial_and_batch_bundle}, fields=["batch_no", "qty", "incoming_rate", "stock_value_difference"], order_by="idx")
    sles = frappe.db.sql(
        """SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value_difference
           FROM `tabStock Ledger Entry`
           WHERE voucher_type='Stock Entry' AND voucher_no=%s AND is_cancelled=0
           ORDER BY name""", (STE_NAME,), as_dict=True)
    print(f"SONUC|ONAYLANDI|{STE_NAME}|status={ste.docstatus}|bundle={fg.serial_and_batch_bundle}")
    print(f"PARTI|{batch.name}|ref={batch.reference_doctype} {batch.reference_name}|plan_qty={batch.qty_to_produce}")
    print(f"BUNDLE_GIRISLERI|{[x.as_dict() for x in b_entries]}")
    print(f"SLE_KONTROL|{sles}")
