import frappe


def execute():
    fis_no = "MAT-STE-2026-00150"
    print(f"=== {fis_no} mevcut durum ve parti takibi ===\n")

    se = frappe.get_doc("Stock Entry", fis_no)
    print(f"Belge durumu: docstatus={se.docstatus}")

    # YMV 0002 batch bilgisi
    bundle_name = None
    for row in se.items:
        if row.item_code == "YMV 0002" and row.serial_and_batch_bundle:
            bundle_name = row.serial_and_batch_bundle
            break

    print(f"YMV 0002 bundle: {bundle_name}")
    if bundle_name:
        bundle = frappe.get_doc("Serial and Batch Bundle", bundle_name)
        print(f"  Voucher: {bundle.voucher_type} / {bundle.voucher_no}")
        for entry in bundle.entries:
            print(f"    Batch: {entry.batch_no} | Qty: {entry.qty} | Depo: {entry.warehouse}")

    # Şimdi bu partinin (2026/189) sonradan kullanılıp kullanılmadığına bakalım
    print("\n=== YMV 0002 batch 2026/189 sonraki hareketler ===\n")
    next_movements = frappe.db.sql("""
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMV 0002'
          AND sle.actual_qty < 0
          AND sle.is_cancelled = 0
          AND sle.posting_date >= '2026-07-08'
        ORDER BY sle.posting_date ASC, sle.creation ASC
    """, as_dict=True)

    for r in next_movements:
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"{r.posting_date} | {r.voucher_type} | {r.voucher_no} | {r.actual_qty:+.2f} | {wh} | batch={r.batch_no or 'YOK'}")

    # Mevcut YMV 0002 stoğu (Sevkiyat)
    print("\n=== YMV 0002 Mevcut Stok ===\n")
    bins = frappe.get_all("Bin",
        filters={"item_code": "YMV 0002"},
        fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f} Kg")
