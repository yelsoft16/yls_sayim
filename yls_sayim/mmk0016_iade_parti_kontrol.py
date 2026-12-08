import frappe


def execute():
    names = [
        "MMK 0016-2025/344-1",
        "MMK 0016/2025/344-1",
        "MMK 0016-2025/344/1",
        "MMK 0016-2025/288/3",
        "MMK 0016-2025/288-3",
        "MMK 0016-2025/127/2",
    ]
    for n in names:
        if frappe.db.exists("Batch", n):
            b = frappe.get_doc("Batch", n)
            print(
                f"VAR|{n}|item={b.item}|qty={b.batch_qty}|disabled={b.disabled}|"
                f"ref={b.reference_doctype or '-'} {b.reference_name or '-'}|mfgy={b.manufacturing_date or '-'}|created={b.creation}"
            )
            # parti depo net stok
            stock = frappe.db.sql(
                """
                SELECT sbe.warehouse, SUM(sbe.qty) net
                FROM `tabSerial and Batch Entry` sbe
                JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
                WHERE sbe.batch_no=%(n)s AND sabb.docstatus=1
                GROUP BY sbe.warehouse
                """,
                {"n": n},
                as_dict=True,
            )
            print(f"  STOK|{stock}")
        else:
            print(f"YOK|{n}")

    # 2025 serisi ne kadar oluşturulmuş
    all25 = frappe.get_all("Batch", filters={"item": "MMK 0016", "name": ["like", "%2025%"]}, fields=["name", "batch_qty", "creation"], order_by="creation")
    print(f"2025_PARTILERI|{[(b.name, b.batch_qty, str(b.creation)) for b in all25]}")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")