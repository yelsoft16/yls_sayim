import frappe


def execute():
    print("=== Mevcut durum ve sorunun çözümü ===\n")

    # 1. MAT-STE-2026-00275 (geçici ters kayıt) durumu
    try:
        se275 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00275")
        print(f"MAT-STE-2026-00275 (ters kayıt): docstatus={se275.docstatus}")
    except Exception as e:
        print(f"MAT-STE-2026-00275: bulunamadı ({e})")

    # 2. MAT-STE-2026-00150 durumu
    se150 = frappe.get_doc("Stock Entry", "MAT-STE-2026-00150")
    print(f"MAT-STE-2026-00150 (asıl fiş): docstatus={se150.docstatus}")

    # 3. MAT-RECO-2026-00096 durumu
    try:
        reco = frappe.get_doc("Stock Reconciliation", "MAT-RECO-2026-00096")
        print(f"MAT-RECO-2026-00096 (Stock Reconciliation): docstatus={reco.docstatus}")
        print(f"  Tarih: {reco.posting_date}")
        print(f"  Purpose: {reco.purpose}")
        print(f"  Items:")
        for it in reco.items:
            print(f"    {it.item_code} | qty={it.qty} | wh={it.warehouse}")
    except Exception as e:
        print(f"MAT-RECO-2026-00096: bulunamadı ({e})")

    # 4. YMV 0002 Sevkiyat'taki mevcut stok
    print("\n=== YMV 0002 Mevcut Stok (Tüm Depolar) ===")
    bins = frappe.get_all("Bin",
        filters={"item_code": "YMV 0002"},
        fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  {wh}: {b.actual_qty:,.2f} Kg")

    # 5. YMV 0002 - 2026/189 partisi için tüm hareketler
    print("\n=== YMV 0002 Batch 2026/189 Tüm Hareketler ===")
    hareketler = frappe.db.sql("""
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse, sle.batch_no
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMV 0002'
          AND sle.batch_no = 'YMV 0002-2026/189'
        ORDER BY sle.posting_date ASC, sle.creation ASC
    """, as_dict=True)
    for r in hareketler:
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.posting_date} | {r.voucher_type:<22} {r.voucher_no:<22} {r.actual_qty:+.2f} | {wh} | {r.batch_no}")
