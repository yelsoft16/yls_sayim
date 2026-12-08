import frappe


def short(text, n=900):
    return " ".join((text or "").split())[-n:]


def execute():
    name = "MAT-DN-2026-00332"
    if not frappe.db.exists("Delivery Note", name):
        print(f"SONUC|BULUNAMADI|{name}")
        return

    doc = frappe.get_doc("Delivery Note", name)
    print(f"BELGE|{doc.name}|status={doc.docstatus}|posting={doc.posting_date} {doc.posting_time}|musteri={doc.customer}|iade={doc.is_return}|modified={doc.modified}")
    print("SATIR|KOD|AD|MIKTAR|BIRIM|KAYNAK_DEPO|BATCH|BUNDLE|SIFIR_DEGER")
    for r in doc.items:
        print(
            f"{r.idx}|{r.item_code}|{r.item_name}|{r.qty}|{r.uom}|{r.warehouse or '-'}|"
            f"{r.batch_no or '-'}|{r.serial_and_batch_bundle or '-'}|{r.allow_zero_valuation_rate}"
        )
        if r.serial_and_batch_bundle:
            entries = frappe.get_all(
                "Serial and Batch Entry",
                filters={"parent": r.serial_and_batch_bundle},
                fields=["batch_no", "qty"],
                order_by="idx",
            )
            print(f"  PAKET|{r.serial_and_batch_bundle}|{[(e.batch_no, e.qty) for e in entries]}")

    print("SON_HATA_KAYITLARI")
    logs = frappe.db.sql(
        """
        SELECT creation, name, method, error
        FROM `tabError Log`
        WHERE creation >= %s
        ORDER BY creation DESC
        LIMIT 15
        """,
        (doc.creation,),
        as_dict=True,
    )
    for x in logs:
        print(f"{x.creation}|{x.name}|{x.method or '-'}|{short(x.error)}")

    print("TANI_TAMAMLANDI|Salt-okuma; belge değiştirilmedi.")
