import frappe

def execute():
    docs = ["ACC-PINV-2026-00163", "ACC-PINV-2026-00164"]
    for name in docs:
        doc = frappe.get_doc("Purchase Invoice", name)
        supplier_name = frappe.db.get_value("Supplier", doc.supplier, "supplier_name") or doc.supplier
        print("=" * 80)
        print(f"Evrak: {doc.name}")
        print(f"Tarih: {doc.posting_date}")
        print(f"Tedarikçi: {supplier_name}")
        print(f"Genel Açıklama: {doc.remarks}")
        print(f"Toplam Tutar: {doc.grand_total}")
        print("Kalemler:")
        for item in doc.items:
            print(f"  - Kod: {item.item_code}")
            print(f"    İsim: {item.item_name}")
            print(f"    Açıklama: {item.description}")
            print(f"    Miktar: {item.qty} {item.uom}")
            print(f"    Birim Fiyat: {item.rate}")
            print(f"    Tutar: {item.amount}")
        print("Vergiler/Hesaplamalar:")
        for tax in doc.taxes:
            print(f"  - {tax.account_head} | {tax.description} | {tax.tax_amount}")
        print()
