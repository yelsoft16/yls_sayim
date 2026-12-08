import frappe
from frappe.utils import getdate


def execute():
    item = frappe.get_doc("Item", "MMA 0001-1")
    print(
        f"ITEM|MMA 0001-1|shelf_life_in_days={item.shelf_life_in_days}|"
        f"batch_auto={item.create_new_batch}|modified={item.modified}|modified_by={item.modified_by}"
    )
    # Raf ömrü değişiklik geçmişi
    versions = frappe.get_all(
        "Version", filters={"ref_doctype": "Item", "docname": "MMA 0001-1"},
        fields=["creation", "owner", "data"], order_by="creation desc", page_length=15,
    )
    for v in versions:
        d = v.data or ""
        if "shelf_life" in d or "expiry" in d.lower():
            print(f"VERSION|{v.creation}|{v.owner}|{d}")

    # Batch expiry kaynağı
    b = frappe.get_doc("Batch", "MMA 0001-2026/238 S")
    print(
        f"BATCH|{b.name}|mfgy={b.manufacturing_date}|expiry={b.expiry_date}|"
        f"created={b.creation}|ref={b.reference_doctype or '-'} {b.reference_name or '-'}"
    )
    print(f"BUGUN|{getdate()}")
    print("MANTIK|expiry < posting_date ise iade/sevk engellenir (Expired).")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")