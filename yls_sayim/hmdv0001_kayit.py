import frappe


def execute():
    # Hatadaki uyarı HMDV 0001 / YMV 0002 üzerinde - is_grp olan 710 yerine alt hesap 710.01.0001 atanmalı
    item_code = "HMDV 0001"
    company = "Furisan Gıda Sanayi"
    expense_account = "710.01.0001 - MAMÜL ÜRETİMİ - Furisan Gıda Sanayi"
    inventory_account = "151.01.0001 - YARI MAMULLER - Furisan Gıda Sanayi"

    if not frappe.db.exists("Item", item_code):
        print(f"HATA: {item_code} bulunamadı")
        return

    item = frappe.get_doc("Item", item_code)
    print(f"Ürün: {item.name} - {item.item_name}")

    target = None
    for d in item.item_defaults or []:
        if getattr(d, "company", None) == company:
            target = d
            break
    if target is None:
        d = item.append("item_defaults", {})
        d.company = company
        target = d
        print("Yeni Item Defaults satırı oluşturuldu.")
    else:
        print("Mevcut Item Defaults satırı bulundu.")

    target.default_inventory_account = inventory_account
    target.expense_account = expense_account
    target.income_account = None
    target.default_cogs_account = None

    item.save(ignore_permissions=True)
    print(f"\n✅ {item_code} güncellendi:")
    print(f"   Inventory : {target.default_inventory_account}")
    print(f"   Expense   : {target.expense_account}")
