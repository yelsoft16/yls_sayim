import frappe


def execute():
    setting = frappe.get_doc("Manufacturing Settings")
    print(f"MANUF_SETTINGS|modified={setting.modified}|modified_by={setting.modified_by}|make_wo_batch={setting.make_serial_no_batch_from_work_order}|material_consumption={setting.material_consumption}")
    print("MANUF_SETTINGS_VERSION")
    versions = frappe.get_all(
        "Version",
        filters={"ref_doctype": "Manufacturing Settings", "docname": "Manufacturing Settings"},
        fields=["name", "creation", "owner", "data"],
        order_by="creation desc",
        page_length=20,
    )
    for v in versions:
        print(f"VERSION|{v.creation}|{v.owner}|{v.data}")

    print("FG_ITEM_VERSION")
    for code in ("MMD 0028", "MMŞ 0001"):
        item = frappe.get_doc("Item", code)
        print(f"ITEM|{code}|modified={item.modified}|modified_by={item.modified_by}|batch={item.has_batch_no}|new_batch={item.create_new_batch}|series={item.batch_number_series or '-'}")
        versions = frappe.get_all(
            "Version", filters={"ref_doctype": "Item", "docname": code},
            fields=["creation", "owner", "data"], order_by="creation desc", page_length=10,
        )
        for v in versions:
            if "batch" in (v.data or "").lower():
                print(f"  VERSION|{v.creation}|{v.owner}|{v.data}")

    print("SON_URETIMLERDE_PARTI_REFERANSI")
    rows = frappe.db.sql(
        """
        SELECT se.name AS stock_entry, se.posting_date, se.posting_time, se.work_order,
               sed.item_code, b.name AS batch_name, b.reference_doctype, b.reference_name, b.creation AS batch_creation
        FROM `tabStock Entry` se
        JOIN `tabStock Entry Detail` sed ON sed.parent=se.name AND sed.is_finished_item=1
        LEFT JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sed.serial_and_batch_bundle
        LEFT JOIN `tabBatch` b ON b.name=sbe.batch_no
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND sed.item_code IN ('MMD 0028','MMŞ 0001')
        ORDER BY se.posting_date DESC, se.posting_time DESC, se.creation DESC
        LIMIT 30
        """,
        as_dict=True,
    )
    for r in rows:
        print(f"PROD|{r.stock_entry}|{r.posting_date} {r.posting_time}|wo={r.work_order or '-'}|item={r.item_code}|batch={r.batch_name or '-'}|batch_ref={r.reference_doctype or '-'} {r.reference_name or '-'}|batch_created={r.batch_creation or '-'}")
    print("TANI_TAMAMLANDI|Salt-okuma; ayar/ürün/parti değişmedi.")
