import frappe


def execute():
    bundle = "SABB-00001903"
    
    print(f"=== Bundle: {bundle} ===\n")
    
    # Serial and Batch Bundle tablosundan
    bundle_doc = frappe.get_doc("Serial and Batch Bundle", bundle)
    print(f"  Item: {bundle_doc.item_code}")
    print(f"  Voucher: {bundle_doc.voucher_type} / {bundle_doc.voucher_no}")
    print(f"  Type: {bundle_doc.type_of_transaction}")
    
    # Entries child table
    print(f"\n  Entries ({len(bundle_doc.entries)} adet):")
    for entry in bundle_doc.entries:
        print(f"    Parti: {entry.batch_no or 'YOK'} | Miktar: {entry.qty} | "
              f"Depo: {entry.warehouse}")
