import frappe


def execute():
    # SM 0003 referansı olan tüm belgeler — genel arama
    print("## SM 0003 REFERANSLARI (genel)")
    checks = [
        ("tabPurchase Invoice", "supplier"),
        ("tabPurchase Receipt", "supplier"),
        ("tabPurchase Order", "supplier"),
        ("tabSales Invoice", "customer"),
        ("tabSales Order", "customer"),
        ("tabDelivery Note", "customer"),
        ("tabPayment Entry", "party"),
        ("tabJournal Entry Account", "party"),
        ("tabQuotation", "party_name"),
    ]
    for tbl, col in checks:
        try:
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{col}` = 'SM 0003'", as_dict=True)[0]["c"]
            print(f"| {tbl} ({col}) | {n} |")
        except Exception as e:
            print(f"| {tbl} | hata: {str(e)[:60]} |")

    # Adres kontrolü doğru sütunlarla
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabAddress`", as_dict=True)
    names = [c["Field"] for c in cols]
    print(f"\n## tabAddress sütunları (ilk 12): {names[:12]}")
    if "supplier" in names:
        addr = frappe.db.sql(
            "SELECT name, address_line1, city FROM `tabAddress` WHERE supplier = 'SM 0003'",
            as_dict=True,
        )
        print(f"SM 0003 adres kaydı: {len(addr)}")
        for a in addr:
            print(f"| {a['address_line1']} | {a['city']} |")

    # Martaş içeren tüm adres/iletişim
    print("\n## ADRES/İLETİŞİMDE 'MARTA':")
    if "supplier" in names:
        r = frappe.db.sql("SELECT name, supplier, address_line1, city FROM `tabAddress` WHERE supplier LIKE '%MART%' LIMIT 10", as_dict=True)
        for a in r:
            print(f"| {a['name']} | {a['supplier']} | {a['address_line1']} | {a['city']} |")
    cont = frappe.db.sql("SELECT name, first_name, last_name FROM `tabContact` WHERE first_name LIKE '%MART%' OR last_name LIKE '%MART%' LIMIT 10", as_dict=True)
    print(f"iletişim kaydı: {len(cont)}")
    for c in cont:
        print(f"| {c['name']} | {c['first_name']} {c['last_name']} |")
    return {}