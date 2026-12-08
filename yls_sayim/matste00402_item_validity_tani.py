import frappe


ITEMS = ["AMB 00017", "AMB 0017", "AMB 00075", "AMB 0075"]
STE = "MAT-STE-2026-00402"


def execute():
    doc = frappe.get_doc("Stock Entry", STE)
    print(f"BELGE|{doc.name}|date={doc.posting_date}|time={doc.posting_time}|wo={doc.work_order}|status={doc.docstatus}")

    print("URUN_DURUMU")
    for code in ITEMS:
        if not frappe.db.exists("Item", code):
            print(f"ITEM|{code}|YOK")
            continue
        row = frappe.db.get_value(
            "Item", code,
            ["name", "item_name", "disabled", "end_of_life", "has_batch_no", "is_stock_item", "modified", "modified_by"],
            as_dict=True,
        )
        print(f"ITEM|{row}")

    print("BELGEDEKI_SATIRLAR")
    for row in doc.items:
        if row.item_code.startswith("AMB"):
            print(f"SATIR|idx={row.idx}|item={row.item_code}|qty={row.qty}|source={row.s_warehouse or '-'}|batch={row.batch_no or '-'}|bundle={row.serial_and_batch_bundle or '-'}")

    wo = frappe.get_doc("Work Order", doc.work_order)
    print("IS_EMRI_GEREKLI_URUNLER")
    for row in wo.required_items:
        if row.item_code.startswith("AMB"):
            print(f"WO_ROW|idx={row.idx}|item={row.item_code}|required={row.required_qty}|transferred={row.transferred_qty}|consumed={row.consumed_qty}|source={row.source_warehouse or '-'}")

    print("HATA_GUNLUKLERI_TAM_METIN")
    for name in ("8b560mu61r", "8b5nt8o65d"):
        if frappe.db.exists("Error Log", name):
            error = frappe.db.get_value("Error Log", name, "error")
            print(f"LOG|{name}|{error}")
    print("TANI_TAMAMLANDI|Salt-okuma; ürün, iş emri ve stok hareketi değiştirilmedi.")
