import frappe


def execute():
    # EMRE GIDA, negatif MMK 0016 satırı içeren taslak/iade faturaları
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.creation, si.is_return, si.return_against, si.docstatus,
               sii.item_code, sii.qty, sii.serial_and_batch_bundle
        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.customer IN ('AE 0007','AE 0007-1')
          AND sii.item_code='MMK 0016'
        ORDER BY si.creation DESC
        """,
        as_dict=True,
    )
    print(f"SI_SATIR_SAYISI|{len(rows)}")
    for r in rows:
        print(
            f"SI|{r.name}|posting={r.posting_date}|creation={r.creation}|is_return={r.is_return}|"
            f"return_against={r.return_against or '-'}|docstatus={r.docstatus}|item={r.item_code}|qty={r.qty}|bundle={r.serial_and_batch_bundle or '-'}"
        )
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")