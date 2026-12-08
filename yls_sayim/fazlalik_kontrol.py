import frappe


def execute():
    print("=== Mevcut Durum ve Fazlalık Analizi ===\n")

    # 1. YMV 0002 Sevkiyat stoğu
    bin_yari_mamul = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    bin_uretim = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Uretim Depo - FURISAN"}, "actual_qty") or 0
    bin_yari = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Yarı Mamül - FURISAN"}, "actual_qty") or 0
    print(f"YMV 0002 Sevkiyat      : {bin_yari_mamul:,.2f} Kg")
    print(f"YMV 0002 Uretim Depo   : {bin_uretim:,.2f} Kg")
    print(f"YMV 0002 Yarı Mamül     : {bin_yari:,.2f} Kg")

    # 2. Son üretimler
    print("\n=== Son YMV 0002 üretim fişleri (Manufacture) ===\n")
    rows = frappe.db.sql("""
        SELECT ste.name, ste.posting_date, ste.work_order, ste.creation
        FROM `tabStock Entry` ste
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code = 'YMV 0002')
        ORDER BY ste.creation DESC
        LIMIT 10
    """, as_dict=True)

    for r in rows:
        saat = str(r.creation.time())[:5] if r.creation else "?"
        print(f"{r.name} | {r.posting_date} {saat} | WO: {r.work_order}")

    # 3. 00279 ters kayıt
    print("\n=== 00279 Ters Kayıt ===")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"  docstatus: {d.docstatus}")
    for r in d.items:
        print(f"  {r.item_code} | {r.qty} | {r.s_warehouse} -> {r.t_warehouse} | batch={r.batch_no}")

    # 4. YMV 0002 batch 2026/189 partisi şu anki stoğu
    print("\n=== YMV 0002 Batch 2026/189 Partisi Stoğu ===\n")
    rows = frappe.db.sql("""
        SELECT sb.batch_no, sle.warehouse, SUM(sle.actual_qty) AS miktar
        FROM `tabStock Ledger Entry` sle
        INNER JOIN `tabSerial and Batch Entry` sb ON sb.parent = sle.serial_and_batch_bundle
        WHERE sle.item_code = 'YMV 0002' AND sb.batch_no = 'YMV 0002-2026/189'
        GROUP BY sb.batch_no, sle.warehouse
        ORDER BY sle.warehouse
    """, as_dict=True)
    for r in rows:
        wh = (r.warehouse or '').replace(' - FURISAN', '')
        print(f"  Batch: {r.batch_no} | {wh} | {r.miktar:,.2f} Kg")

    # 5. Toplam fazlalık
    print("\n=== Sonuç ===")
    total_yari = bin_yari_mamul + bin_uretim + bin_yari
    print(f"Toplam YMV 0002 stoğu (Tüm depolar): {total_yari:,.2f} Kg")
    if total_yari > 0:
        print("→ Bu miktar Üretim/Üretim Depo'ya transfer edilmeli veya satışa gönderilmeli")
    else:
        print("→ Stok sıfır")
