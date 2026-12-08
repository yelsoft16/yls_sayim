import frappe


def execute():
    item_code = "AMB 0019"

    if not frappe.db.exists("Item", item_code):
        print(f"HATA: {item_code} bulunamadi")
        return

    item = frappe.get_doc("Item", item_code)
    once = getattr(item, "has_batch_no", None)
    once_series = getattr(item, "batch_number_series", None)

    item.has_batch_no = 1
    # Parti numarası otomatik üretilsin diye seri tanımlıysa dokunmuyoruz; yoksa boş bırakıyoruz.
    item.save(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache(doctype="Item")

    updated = frappe.get_doc("Item", item_code)
    sonra = getattr(updated, "has_batch_no", None)
    sonra_series = getattr(updated, "batch_number_series", None)

    print(f"Item: {updated.name} - {updated.item_name}")
    print(f"Has Batch No: {once} -> {sonra}")
    print(f"Batch Number Series: {once_series or 'YOK'} -> {sonra_series or 'YOK'}")
    print("✅ Parti numarası takibi açıldı.")
