import frappe


def execute():
    code = "HMŞ 0003"
    company = "Furisan Gıda Sanayi"
    item = frappe.get_doc("Item", code)
    company_doc = frappe.get_doc("Company", company)
    print(f"URUN|{code}|item_group={item.item_group}|stock={item.is_stock_item}")
    print("ITEM_DEFAULTLER")
    for d in item.item_defaults:
        print(f"company={d.company}|expense={d.expense_account or '-'}|income={d.income_account or '-'}|inventory={d.default_inventory_account or '-'}")
    print(f"SIRKET|{company}|stock_adjustment={company_doc.stock_adjustment_account}|cost_center={company_doc.cost_center}")

    print("AYNI_GRUP_URUNLERI")
    others = frappe.get_all(
        "Item",
        filters={"item_group": item.item_group, "disabled": 0},
        fields=["name", "item_name"],
        order_by="name",
        page_length=1000,
    )
    for x in others:
        defs = frappe.get_all("Item Default", filters={"parent": x.name, "company": company}, fields=["expense_account", "income_account", "default_inventory_account"])
        if defs:
            d = defs[0]
            print(f"{x.name}|{x.item_name}|expense={d.expense_account or '-'}|income={d.income_account or '-'}|inventory={d.default_inventory_account or '-'}")

    print("HESAP_KONTROL")
    accounts = frappe.get_all("Account", filters={"company": company, "is_group": 0}, fields=["name", "account_name", "root_type"], order_by="name", page_length=5000)
    for a in accounts:
        searchable = f"{a.name} {a.account_name}".lower()
        if any(term in searchable for term in ("satılan", "satilan", "maliyet", "cost", "ticari mal")):
            print(f"{a.name}|root={a.root_type}")
    print("TANI_TAMAMLANDI|Salt-okuma; hesap ataması yapılmadı.")
