import frappe


def execute():
    print("=== YMV 0002 / 2026/189 PARTİ HAREKETLERİ (tam liste) ===\n")

    # Hem cancel edilen hem aktif hareketleri görmek için
    rows = frappe.db.sql("""
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no, sle.is_cancelled, sle.creation
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMV 0002'
          AND sle.batch_no = 'YMV 0002-2026/189'
        ORDER BY sle.posting_date ASC, sle.creation ASC
    """, as_dict=True)

    for r in rows:
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        c = "İPTAL" if r.is_cancelled else "AKTİF"
        print(f"{r.posting_date} | {c:<6} | {r.voucher_type:<22} {r.voucher_no:<22} {r.actual_qty:+.2f} | {wh} | {r.batch_no}")

    # Stok durumu
    print("\n=== YMV 0002 Mevcut Stok ===\n")
    bins = frappe.get_all("Bin", filters={"item_code": "YMV 0002"}, fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f} Kg")

    # 00150 ve 00276'nın durumu
    print("\n=== Fişlerin durumu ===\n")
    for fn in ["MAT-STE-2026-00150", "MAT-STE-2026-00275", "MAT-STE-2026-00276", "MAT-RECO-2026-00096"]:
        try:
            d = frappe.get_doc("Stock Entry" if "STE" in fn else "Stock Reconciliation", fn)
            print(f"{fn}: docstatus={d.docstatus}")
        except Exception as e:
            print(f"{fn}: {e}")
