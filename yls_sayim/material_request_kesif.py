import frappe


def execute():
    for tbl in ["tabMaterial Request", "tabMaterial Request Item"]:
        cols = frappe.db.sql(f"SHOW COLUMNS FROM `{tbl}`", as_dict=True)
        print(f"## {tbl}: {[c['Field'] for c in cols]}\n")
    rows = frappe.db.sql(
        """
        SELECT name, transaction_date, DATE(creation) kayit, docstatus, status, material_request_type,
               company, set_warehouse, per_ordered
        FROM `tabMaterial Request` ORDER BY transaction_date DESC
        """,
        as_dict=True,
    )
    print(f"## TÜM MATERIAL REQUEST KAYITLARI: {len(rows)}")
    for r in rows:
        print(f"| {r['name']} | {r['transaction_date']} | kayıt={r['kayit']} | ds={r['docstatus']} | {r['status']} | {r['material_request_type']} | depo={r['set_warehouse']} | sipariş%={r['per_ordered']} |")
        items = frappe.db.sql(
            "SELECT item_code, item_name, qty, uom, warehouse FROM `tabMaterial Request Item` WHERE parent=%s ORDER BY idx",
            r["name"],
            as_dict=True,
        )
        for i in items:
            print(f"   - {i['item_code']} - {i['item_name']} | {float(i['qty'] or 0):,.2f} {i['uom']} | {i['warehouse']}")
    print("\n## EYLÜL 2026 KONTROLÜ")
    eyl = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabMaterial Request`
        WHERE (transaction_date >= '2026-09-01' AND transaction_date <= '2026-09-30')
           OR (DATE(creation) >= '2026-09-01' AND DATE(creation) <= '2026-09-30')
        """,
        as_dict=True,
    )
    print("Eylül 2026 (tarih veya kayıt):", eyl[0]["c"])
    return {}