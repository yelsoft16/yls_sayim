import frappe


def execute():
    name = "MAT-STE-2026-00345"
    se = frappe.get_doc("Stock Entry", name)
    print(f"Belge={name}|docstatus={se.docstatus}|tür={se.purpose}|iş_emri={se.work_order}")

    print("\n--- İş emrinin mevcut onaylı üretim fişleri ---")
    prior = frappe.get_all(
        "Stock Entry",
        filters={"work_order": se.work_order, "docstatus": 1, "purpose": "Manufacture"},
        fields=["name", "posting_date", "posting_time", "docstatus"],
    )
    print(prior or "Yok")

    print("\n--- Parti/seri gerektiren tüketim satırları ve paket kontrolü ---")
    for row in se.items:
        if not row.s_warehouse:
            print(f"EKSİK_KAYNAK|satır={row.idx}|{row.item_code}|qty={row.qty}")
        item = frappe.get_cached_doc("Item", row.item_code)
        if item.has_batch_no or item.has_serial_no:
            print(
                f"SATIR|{row.idx}|{row.item_code}|qty={row.qty}|batch_takip={item.has_batch_no}|"
                f"pasif={item.disabled}|batch={row.batch_no or '-'}|bundle={row.serial_and_batch_bundle or '-'}"
            )
            if row.serial_and_batch_bundle:
                bundle = frappe.get_doc("Serial and Batch Bundle", row.serial_and_batch_bundle)
                bqty = sum((x.qty or 0) for x in bundle.entries)
                print(f" BUNDLE|{bundle.name}|status={bundle.docstatus}|direction={bundle.type_of_transaction}|toplam={bqty}|entry={[f'{x.batch_no}:{x.qty}' for x in bundle.entries]}")

    print("\n--- Kaydetme öncesi controller doğrulaması (DB yazmadan, işlem geri alınıyor) ---")
    try:
        frappe.db.savepoint("pre_save_check")
        se.run_method("validate")
        se.run_method("before_save")
        print("SONUC|Controller validate + before_save geçti. Bu taslak için bu aşamada engel yok.")
    except Exception as exc:
        print(f"SONUC|ENGEL|{type(exc).__name__}|{exc}")
    finally:
        frappe.db.rollback(save_point="pre_save_check")

    print("\n--- Bu belge oluşturulduktan sonraki Error Log kayıtları ---")
    errors = frappe.db.sql(
        """
        SELECT creation, name, error FROM `tabError Log`
        WHERE creation >= %s
        ORDER BY creation DESC LIMIT 20
        """,
        (se.creation,),
        as_dict=True,
    )
    for e in errors:
        msg = " ".join((e.error or "").split())
        print(f"{e.creation}|{e.name}|{msg[-800:]}")

    print("\nKontrol tamamlandı.")
