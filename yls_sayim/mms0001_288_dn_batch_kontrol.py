import frappe


DNs = [
    "MAT-DN-2026-00291", "MAT-DN-2026-00335",  # ALTINOĞULLARI 288'ler
    "MAT-DN-2026-00290", "MAT-DN-2026-00360",  # TÜRKMENLER 288'ler
]


def execute():
    for dn_name in DNs:
        if not frappe.db.exists("Delivery Note", dn_name):
            print(f"DN|{dn_name}|YOK")
            continue
        dn = frappe.get_doc("Delivery Note", dn_name)
        line = next((d for d in dn.items if d.item_code == "MMŞ 0001"), None)
        print(
            f"DN|{dn_name}|date={dn.posting_date}|customer={dn.customer}|{dn.customer_name}|"
            f"qty={line.qty if line else '-'}|so={line.against_sales_order if line else '-'}"
        )
        # Bu DN'nin hangi partiden çektiği (bundle)
        if line and line.serial_and_batch_bundle:
            bundle = frappe.get_doc("Serial and Batch Bundle", line.serial_and_batch_bundle)
            for be in bundle.entries:
                print(f"  BUNDLE|{bundle.name}|batch={be.batch_no}|qty={be.qty}")
        elif line:
            # bundle alanı yoksa SLE üzerinden
            sle = frappe.db.sql(
                """
                SELECT sabb.name AS bundle, sabe.batch_no, sabe.qty
                FROM `tabStock Ledger Entry` sle
                LEFT JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sle.serial_and_batch_bundle
                LEFT JOIN `tabSerial and Batch Entry` sabe ON sabe.parent=sabb.name
                WHERE sle.voucher_type='Delivery Note' AND sle.voucher_no=%(dn)s
                  AND sle.item_code='MMŞ 0001' AND sle.is_cancelled=0
                """,
                {"dn": dn_name},
                as_dict=True,
            )
            for s in sle:
                print(f"  SLE|bundle={s.bundle}|batch={s.batch_no}|qty={s.qty}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")