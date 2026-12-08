import frappe


def execute():
    doc = frappe.get_doc("Delivery Note", "MAT-DN-2026-00332")
    row = doc.items[0]
    item = frappe.get_doc("Item", row.item_code)
    print(f"URUN|{item.name}|batch={item.has_batch_no}|serial={item.has_serial_no}|pasif={item.disabled}|sifir_deger={item.allow_zero_valuation_rate}")

    print("BIN")
    for b in frappe.get_all("Bin", filters={"item_code": row.item_code}, fields=["warehouse", "actual_qty", "reserved_qty", "projected_qty", "stock_value", "valuation_rate"]):
        print(f"{b.warehouse}|actual={b.actual_qty}|reserved={b.reserved_qty}|projected={b.projected_qty}|value={b.stock_value}|rate={b.valuation_rate}")

    print("SON_SLE_HEDEF_DEPO")
    sles = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty,
               qty_after_transaction, valuation_rate, stock_value, is_cancelled
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND warehouse=%s
        ORDER BY posting_datetime DESC, creation DESC
        LIMIT 30
        """, (row.item_code, row.warehouse), as_dict=True)
    for x in sles:
        print(f"{x.posting_date} {x.posting_time}|{x.voucher_type} {x.voucher_no}|qty={x.actual_qty}|after={x.qty_after_transaction}|rate={x.valuation_rate}|value={x.stock_value}|iptal={x.is_cancelled}")

    print("BASKA_TASLAKLAR")
    drafts = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.posting_time, dn.customer, dni.qty, dni.warehouse,
               dni.batch_no, dni.serial_and_batch_bundle
        FROM `tabDelivery Note` dn JOIN `tabDelivery Note Item` dni ON dni.parent=dn.name
        WHERE dn.docstatus=0 AND dn.name != %s AND dni.item_code=%s
        ORDER BY dn.modified DESC
        """, (doc.name, row.item_code), as_dict=True)
    for x in drafts:
        print(f"{x.name}|{x.posting_date} {x.posting_time}|{x.customer}|qty={x.qty}|warehouse={x.warehouse}|batch={x.batch_no or '-'}|bundle={x.serial_and_batch_bundle or '-'}")

    print("SIMULASYON")
    try:
        frappe.db.savepoint("dn_submit_check")
        doc.run_method("before_submit")
        doc.run_method("validate")
        print("VALIDATE|GECTI")
        doc.run_method("on_submit")
        print("ON_SUBMIT|GECTI")
    except Exception as e:
        print(f"ENGEL|{type(e).__name__}|{e}")
    finally:
        frappe.db.rollback(save_point="dn_submit_check")
    print("SIMULASYON_SON|DB geri alindi; belgeye dokunulmadi.")
