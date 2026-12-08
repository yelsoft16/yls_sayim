import frappe


def execute():
    item_code = "HMİ 0002"
    se_name = "MAT-ARE-2026-00120"

    print("=== ITEM KARTI ===")
    if frappe.db.exists("Item", item_code):
        item = frappe.get_doc("Item", item_code)
        print(f"Item: {item.name}")
        print(f"Ad: {item.item_name}")
        print(f"Stok birimi: {item.stock_uom}")
        for f in item.meta.fields:
            fn = (f.fieldname or "").lower()
            lb = (f.label or "").lower()
            if any(k in fn for k in ["warehouse", "depo", "kabul"]) or any(k in lb for k in ["warehouse", "depo", "kabul"]):
                val = getattr(item, f.fieldname, None)
                print(f"  {f.fieldname} | etiket={f.label} | deger={val}")
    else:
        print("Item bulunamadi")

    print("\n=== STOCK ENTRY ===")
    if frappe.db.exists("Stock Entry", se_name):
        se = frappe.get_doc("Stock Entry", se_name)
        print(f"Fis: {se.name}")
        print(f"Tip: {se.stock_entry_type}")
        print(f"Durum: {se.docstatus}")
        print(f"Kaynak depo: {getattr(se, 'from_warehouse', None)}")
        print(f"Hedef depo: {getattr(se, 'to_warehouse', None)}")
        print(f"Is emri: {getattr(se, 'work_order', None)}")
        print(f"Satici/tedarikci?: {getattr(se, 'supplier', None)}")
        print(f"Urun sayisi: {len(se.items)}")
        for i, row in enumerate(se.items, 1):
            if row.item_code == item_code:
                print(f"\nSatir #{i} (ilgili satir)")
                print(f"  item_code={row.item_code}")
                print(f"  qty={row.qty}")
                print(f"  s_warehouse={getattr(row, 's_warehouse', None)}")
                print(f"  t_warehouse={getattr(row, 't_warehouse', None)}")
                print(f"  batch_no={getattr(row, 'batch_no', None)}")
                print(f"  basic_rate={getattr(row, 'basic_rate', None)}")
                print(f"  basic_amount={getattr(row, 'basic_amount', None)}")
                print(f"  valuation_rate={getattr(row, 'valuation_rate', None)}")
                print(f"  additional_cost={getattr(row, 'additional_cost', None)}")
                print(f"  idx={row.idx}")
                print("  Uyari alanlari:")
                for f in row.meta.fields:
                    fn = (f.fieldname or "").lower()
                    lb = (f.label or "").lower()
                    if any(k in fn for k in ["color", "status", "flag", "warning", "batch", "warehouse"]) or any(k in lb for k in ["renk", "uyari", "batch", "depo", "durum"]):
                        val = getattr(row, f.fieldname, None)
                        print(f"    {f.fieldname} | etiket={f.label} | deger={val}")
        # Print doc fields that may influence row color in UI
        print("\nGenel alanlar:")
        for f in se.meta.fields:
            fn = (f.fieldname or "").lower()
            lb = (f.label or "").lower()
            if any(k in fn for k in ["status", "warehouse", "batch", "color", "alert"]) or any(k in lb for k in ["durum", "depo", "batch", "renk", "uyari"]):
                print(f"  {f.fieldname} | etiket={f.label} | deger={getattr(se, f.fieldname, None)}")
    else:
        print("Stock Entry bulunamadi")
