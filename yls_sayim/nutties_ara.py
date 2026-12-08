import frappe


def execute():
    # 1) Müşteri kartında NUTTIES ara
    print("## MÜŞTERİ ARAMA: *NUTT*")
    custs = frappe.db.sql(
        "SELECT name, customer_name, disabled FROM `tabCustomer` WHERE customer_name LIKE '%%NUTT%%' OR name LIKE '%%NUTT%%'",
        as_dict=True)
    for c in custs:
        print(f"| {c['name']} | {c['customer_name']} | pasif={c['disabled']} |")
    if not custs:
        print("(NUTT içeren müşteri yok)")

    # 2) Benzer yazımlar: NUTIS, NUTİS, NUTTY, NUTS
    print("\n## BENZER YAZIMLAR")
    for kw in ("NUTIS", "NUTİS", "NUTTY", "NUTS", "NUTİ", "NUTIE", "NUTTİES", "NUTTIES"):
        rows = frappe.db.sql(
            "SELECT name, customer_name, disabled FROM `tabCustomer` WHERE UPPER(customer_name) LIKE %s OR UPPER(name) LIKE %s LIMIT 10",
            (f"%{kw}%", f"%{kw}%"), as_dict=True)
        if rows:
            print(f"-- {kw}: {len(rows)}")
            for r in rows:
                print(f"| {r['name']} | {r['customer_name']} | pasif={r['disabled']} |")
    return {}