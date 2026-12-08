import frappe


BATCH = "MME 0003-2026/173/2"
ITEM = "MME 0003"


def execute():
    moves = frappe.db.sql(
        """
        SELECT sabb.type_of_transaction, sabb.voucher_type, sabb.voucher_no,
               sabb.creation AS bundle_creation, sabe.warehouse, sabe.qty, sabe.is_outward
        FROM `tabSerial and Batch Entry` sabe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sabe.parent
        WHERE sabe.batch_no=%(batch)s AND sabb.docstatus=1
        ORDER BY sabb.creation, sabb.name, sabe.idx
        """,
        {"batch": BATCH},
        as_dict=True,
    )

    for m in moves:
        if m.is_outward and m.voucher_type == "Delivery Note":
            dn = frappe.get_doc("Delivery Note", m.voucher_no)
            line = next((d for d in dn.items if d.item_code == ITEM), None)
            print(
                f"SEVK|{m.voucher_no}|date={dn.posting_date}|musteri_kodu={dn.customer}|"
                f"musteri={dn.customer_name}|adet={-m.qty}|uom={line.uom if line else '-'}|"
                f"tutar={line.amount if line else '-'}|siparis={line.against_sales_order if line else '-'}"
            )
        elif m.is_outward and m.voucher_type == "Stock Entry":
            se = frappe.db.get_value(
                "Stock Entry", m.voucher_no,
                ["purpose", "work_order", "posting_date"], as_dict=True,
            )
            print(
                f"DIGER|{m.voucher_no}|tip=Stock Entry|tarih={se.posting_date}|"
                f"purpose={se.purpose}|wo={se.work_order or '-'}|adet={-m.qty}|depo={m.warehouse}"
            )
        elif not m.is_outward:
            print(f"URETIM_GIRIS|{m.voucher_no}|depo={m.warehouse}|adet={m.qty}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
