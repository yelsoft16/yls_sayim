import frappe


def execute():
    item_code = "HMDV 0001"
    print(f"=== {item_code} - Stok Hesabı Kontrolü ===\n")

    if not frappe.db.exists("Item", item_code):
        print(f"HATA: {item_code} bulunamadı")
        return

    item = frappe.get_doc("Item", item_code)
    print(f"Ürün: {item.name} - {item.item_name}")
    print(f"Item Group: {item.item_group}")
    print(f"Brand: {getattr(item, 'brand', None) or '(tanımsız)'}")
    print(f"Stok UOM: {item.stock_uom}")

    # Item üzerindeki inventory account alanları
    print("\n=== Item Üzerindeki Hesap Alanları ===")
    for f in item.meta.fields:
        if 'account' in (f.fieldname or '').lower() or 'hesap' in (f.label or '').lower():
            print(f"  {f.fieldname} | etiket={f.label} | değer={getattr(item, f.fieldname, None)}")

    # Item Defaults üzerindeki hesaplar
    print("\n=== Item Defaults ===")
    for d in getattr(item, 'item_defaults', []) or []:
        print(f"  Şirket: {d.company}")
        for f in d.meta.fields:
            if 'account' in (f.fieldname or '').lower():
                print(f"    {f.fieldname} = {getattr(d, f.fieldname, None)}")

    # Item Group üzerindeki hesaplar
    print("\n=== Item Group Üzerindeki Hesaplar ===")
    ig = frappe.get_doc("Item Group", item.item_group)
    for f in ig.meta.fields:
        if 'account' in (f.fieldname or '').lower():
            print(f"  {f.fieldname} = {getattr(ig, f.fieldname, None)}")

    # Company default inventory account
    print("\n=== Company - Stok Hesabı ===")
    company = frappe.defaults.get_user_default("Company") or "Furisan Gıda Sanayi"
    comp = frappe.get_doc("Company", company)
    print(f"  Default Inventory Account: {getattr(comp, 'default_inventory_account', None)}")
