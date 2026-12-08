import frappe


def execute():
    print("=== MAT-STE-2026-00152 (09.07.2026) İptal/Üretim Analizi ===\n")

    # 1. 00152 fişini incele
    se152 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00152")
    print(f"00152 durum: docstatus={se152.docstatus}")
    print(f"  posting_date: {se152.posting_date}")
    print(f"  stock_entry_type: {se152.stock_entry_type}")
    print(f"  work_order: {se152.work_order}")
    print()

    print("00152 içeriği:")
    for r in se152.items:
        sw = (r.s_warehouse or '').replace(' - FURISAN', '')
        tw = (r.t_warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.item_code:<14} {r.qty:>10,.2f} {r.stock_uom or '':<6} {sw:<22} -> {tw}")

    # 2. YMV 0002 batch 2026/189 partisi şu anki stoğu
    print("\n=== YMV 0002 Batch 2026/189 Stok Hareketleri ===\n")
    rows = frappe.db.sql("""
        SELECT sle.posting_date, sle.creation, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMV 0002' AND sle.batch_no = 'YMV 0002-2026/189'
        ORDER BY sle.creation ASC
    """, as_dict=True)
    for r in rows:
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        saat = str(r.creation.time())[:5] if r.creation else "?"
        print(f"  {r.posting_date} {saat} | {r.voucher_type:<20} {r.voucher_no:<24} {r.actual_qty:+.2f} | {wh} | {r.batch_no}")

    # 3. MMD 0022 son üretim bilgisi
    print("\n=== MMD 0022 Son Üretim (00152) ===\n")
    if se152.docstatus == 1:
        md_rows = frappe.db.sql("""
            SELECT item_code, qty, stock_uom
            FROM `tabStock Entry Detail`
            WHERE parent = 'MAT-STE-2026-00152' AND t_warehouse IS NOT NULL
        """, as_dict=True)
        for r in md_rows:
            print(f"  Çıktı: {r.item_code} {r.qty} {r.stock_uom}")

    # 4. 00279 ters kayıt detayı
    print("\n=== 00279 Ters Kayıt (önceki) ===\n")
    d279 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"  docstatus: {d279.docstatus}")
    for r in d279.items:
        wh = (r.t_warehouse or r.s_warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.item_code} | {r.qty} | {wh} | batch={r.batch_no} | basic_rate={r.basic_rate}")

    # 5. YMV 0002 mevcut stok
    print("\n=== YMV 0002 Mevcut Stok ===")
    bins = frappe.get_all("Bin", filters={"item_code": "YMV 0002", "actual_qty": ["!=", 0]}, fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f}")
