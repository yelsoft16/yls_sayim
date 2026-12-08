import frappe


def execute():
    # 720.x grubunda 'İLK MADDE' geçen hesaplar
    print("=== 720.x grubunda 'İLK MADDE' geçen hesaplar ===\n")
    candidates = frappe.get_all("Account",
        filters={"company": "Furisan Gıda Sanayi", "account_name": ["like", "%İLK MADDE%"]},
        fields=["name", "account_name", "account_number"],
        order_by="account_number asc")
    for c in candidates:
        print(f"  {c.account_number} | {c.name} | {c.account_name}")

    # ya da 720.x ile başlayan tüm hesaplar
    print("\n=== 720.x grubu (Direkt giderler) ===\n")
    all720 = frappe.get_all("Account",
        filters={"company": "Furisan Gıda Sanayi", "name": ["like", "720.%"]},
        fields=["name", "account_name", "account_number"],
        order_by="account_number asc",
        page_length=200)
    for c in all720:
        print(f"  {c.account_number} | {c.account_name}")
