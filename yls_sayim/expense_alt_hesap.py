import frappe


def execute():
    # 710'un alt hesapları (parent: "710 - DİREKT İLK MADDE VE MALZEME GİDERLERİ HESABI - Furisan Gıda Sanayi")
    parent = "710 - DİREKT İLK MADDE VE MALZEME GİDERLERİ HESABI - Furisan Gıda Sanayi"
    parent_no = "710"
    print(f"=== {parent} altındaki alt hesaplar ===\n")

    children = frappe.get_all("Account",
        filters={"company": "Furisan Gıda Sanayi", "parent_account": parent, "is_group": 0},
        fields=["name", "account_name", "account_number"],
        order_by="account_number asc")

    if not children:
        print("Alt hesap bulunamadı, 710'la başlayan tüm aktif hesaplara bakıyorum.")
        children = frappe.get_all("Account",
            filters={"company": "Furisan Gıda Sanayi", "name": ["like", "710.%"], "is_group": 0},
            fields=["name", "account_name", "account_number"],
            order_by="account_number asc")

    for c in children:
        print(f"  {c.account_number:<10} {c.name:<70} (group: {c.is_group})")

    # Item üzerindeki mevcut atama
    print("\n=== HMDV 0001 ve YMV 0002 Item Defaults ===")
    for ic in ["HMDV 0001", "YMV 0002"]:
        if frappe.db.exists("Item", ic):
            item = frappe.get_doc("Item", ic)
            for d in item.item_defaults or []:
                inv = getattr(d, "default_inventory_account", None)
                exp = getattr(d, "expense_account", None)
                print(f"  {ic} | inv: {inv} | exp: {exp}")
