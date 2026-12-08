import frappe


def execute():
    # Inventory account'ı zaten biliyoruz: 150.02.0001
    # Expense account için doğru adı çekelim
    print("=== Hesap Kontrolü ===\n")

    # Stok hesabı
    inv = frappe.db.get_value("Account", {"name": ["like", "150.02.0001%"]}, ["name", "account_name"])
    print(f"Stok hesabı (150.02.0001): {inv}")

    # Olası expense hesapları
    candidates = frappe.get_all("Account",
        filters={"company": "Furisan Gıda Sanayi", "account_type": "Expense Account"},
        fields=["name", "account_name", "account_number"],
        order_by="account_number asc")
    print(f"\nExpense Account adayları ({len(candidates)} adet):")
    for c in candidates:
        print(f"  {c.account_number} | {c.name} | {c.account_name}")
