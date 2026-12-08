import frappe


STE_NAME = "MAT-STE-2026-00400"
WORK_ORDER = "MFG-WO-2026-00235"
FINISHED_ITEM = "MMD 0028"


def execute():
    doc = frappe.get_doc("Stock Entry", STE_NAME)
    if doc.docstatus == 1:
        print(f"SONUC|ZATEN_ONAYLI|{STE_NAME}")
        return
    if doc.docstatus != 0:
        raise frappe.ValidationError(f"Taslak olmayan stok hareketi onaylanamaz: {STE_NAME}")
    if doc.purpose != "Manufacture" or doc.work_order != WORK_ORDER:
        raise frappe.ValidationError("Belge amacı veya iş emri beklenen kapsamdan farklı; işlem durduruldu.")

    fg_rows = [r for r in doc.items if r.is_finished_item]
    if len(fg_rows) != 1 or fg_rows[0].item_code != FINISHED_ITEM or fg_rows[0].qty != 90:
        raise frappe.ValidationError("Mamül satırı tanıdaki kapsamdan farklı; işlem durduruldu.")

    zero_rate_rows = [r for r in doc.items if not r.basic_rate and r.s_warehouse]
    unallowed = [r.item_code for r in zero_rate_rows if not r.allow_zero_valuation_rate]
    if unallowed:
        raise frappe.ValidationError(f"Sıfır değerli fakat izin verilmeyen satırlar: {', '.join(unallowed)}")

    # On submit, ERPNext assigns the finished-good batch/bundle linked to this Work Order.
    try:
        doc.submit()
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise

    doc = frappe.get_doc("Stock Entry", STE_NAME)
    fg = next(r for r in doc.items if r.is_finished_item)
    batch_entries = []
    if fg.serial_and_batch_bundle:
        batch_entries = frappe.get_all(
            "Serial and Batch Entry",
            filters={"parent": fg.serial_and_batch_bundle},
            fields=["batch_no", "qty", "incoming_rate", "stock_value_difference"],
            order_by="idx",
        )

    valid_batches = []
    for e in batch_entries:
        valid_batches.append(
            frappe.db.get_value("Batch", e.batch_no, ["name", "reference_name", "reference_doctype", "use_batchwise_valuation"], as_dict=True)
        )

    sle = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value_difference
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Stock Entry' AND voucher_no=%s AND is_cancelled=0
        ORDER BY name
        """,
        (STE_NAME,),
        as_dict=True,
    )
    print(f"SONUC|ONAYLANDI|{STE_NAME}|status={doc.docstatus}|output_bundle={fg.serial_and_batch_bundle or '-'}")
    print(f"MAMUL_PARTISI|{[x.as_dict() for x in batch_entries]}")
    print(f"IS_EMRI_BAGLANTISI|{valid_batches}")
    print(f"SLE_KONTROL|{sle}")
