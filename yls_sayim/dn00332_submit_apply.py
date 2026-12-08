import frappe


def execute():
    name = "MAT-DN-2026-00332"
    doc = frappe.get_doc("Delivery Note", name)

    if doc.docstatus == 1:
        print(f"SONUC|Zaten onaylı|{name}")
        return
    if doc.docstatus == 2:
        raise frappe.ValidationError(f"İptal edilmiş belge onaylanamaz: {name}")

    expected_modified = "2026-08-12 16:59:19.300529"
    if str(doc.modified) != expected_modified:
        raise frappe.ValidationError(
            f"Belge tanıdan sonra değişmiş; yanlış sürümü onaylamamak için işlem durduruldu. Güncel: {doc.modified}"
        )

    try:
        doc.submit()
        frappe.db.commit()
    except Exception:
        frappe.db.rollback()
        raise

    check = frappe.db.get_value("Delivery Note", name, ["docstatus", "status", "modified"], as_dict=True)
    sle = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value_difference
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Delivery Note' AND voucher_no=%s AND is_cancelled=0
        ORDER BY name
        """,
        (name,),
        as_dict=True,
    )
    print(f"SONUC|ONAYLANDI|{name}|{check}")
    print(f"SLE_KONTROL|{sle}")
