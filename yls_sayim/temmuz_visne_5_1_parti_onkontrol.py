import frappe

ITEM_CODE = "MMV 0001-1"
START_DATE = "2026-07-01"
END_DATE = "2026-07-31"


def execute():
    # Üretim çıkış (t_warehouse dolu) satırları; SLE üzerinden 82.247 adetle eşleşmesi beklenir.
    rows = frappe.db.sql(
        """
        SELECT
            se.posting_date,
            se.posting_time,
            se.name AS stock_entry,
            se.stock_entry_type,
            sed.name AS detail_row,
            sed.item_code,
            sed.item_name,
            sed.qty,
            sed.transfer_qty,
            sed.t_warehouse,
            sed.serial_and_batch_bundle,
            sed.batch_no,
            sabb.type_of_transaction AS bundle_transaction,
            COUNT(sabbe.name) AS bundle_entry_count,
            GROUP_CONCAT(DISTINCT sabbe.batch_no ORDER BY sabbe.batch_no SEPARATOR ', ') AS bundle_batches,
            SUM(COALESCE(sabbe.qty, 0)) AS bundle_qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        LEFT JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sed.serial_and_batch_bundle
        LEFT JOIN `tabSerial and Batch Entry` sabbe ON sabbe.parent = sabb.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND sed.item_code = %(item_code)s
          AND sed.t_warehouse IS NOT NULL
        GROUP BY
            se.posting_date, se.posting_time, se.name, se.stock_entry_type,
            sed.name, sed.item_code, sed.item_name, sed.qty, sed.transfer_qty,
            sed.t_warehouse, sed.serial_and_batch_bundle, sed.batch_no,
            sabb.type_of_transaction
        ORDER BY se.posting_date, se.posting_time, se.name
        """,
        {"start_date": START_DATE, "end_date": END_DATE, "item_code": ITEM_CODE},
        as_dict=True,
    )

    print("=== ON KONTROL | TEMMUZ 2026 STANDART VİŞNE KONSERVESİ 5/1 ===")
    print("KOD | ÜRÜN | KAYNAK | ADET")
    print(f"{ITEM_CODE} | VİŞNE KONSERVESİ 5/1 Kg TNK | Manufacture / t_warehouse çıktı | {sum(float(r.qty or 0) for r in rows):,.3f}")
    print(f"Evrak/çıktı satırı: {len(rows)}")
    print()
    print("TARİH | EVRAK | MİKTAR | HEDEF DEPO | BUNDLE | SATIR batch_no | BUNDLE PARTİLERİ | BUNDLE MİKTARI")
    missing = []
    mismatch = []
    for r in rows:
        bundle_batches = r.bundle_batches or "—"
        direct_batch = r.batch_no or "—"
        bundle = r.serial_and_batch_bundle or "—"
        print(
            f"{r.posting_date} | {r.stock_entry} | {float(r.qty or 0):,.3f} | {r.t_warehouse} | "
            f"{bundle} | {direct_batch} | {bundle_batches} | {float(r.bundle_qty or 0):,.3f}"
        )
        if not r.serial_and_batch_bundle and not r.batch_no:
            missing.append(r.stock_entry)
        elif r.serial_and_batch_bundle and abs(float(r.bundle_qty or 0) - float(r.qty or 0)) > 0.0001:
            mismatch.append((r.stock_entry, float(r.qty or 0), float(r.bundle_qty or 0)))

    print()
    print("=== PARTİ VERİ KALİTESİ ===")
    print(f"Bundle/parti bilgisi olmayan üretim evrakı: {len(missing)}")
    if missing:
        print("Eksik: " + ", ".join(missing))
    print(f"Bundle miktarı ürün miktarıyla uyuşmayan evrak: {len(mismatch)}")
    for x in mismatch:
        print(f"Uyumsuz: {x[0]} | üretim={x[1]:,.3f} | bundle={x[2]:,.3f}")

    return {
        "production_qty": sum(float(r.qty or 0) for r in rows),
        "rows": len(rows),
        "batch_missing": len(missing),
        "batch_mismatch": len(mismatch),
    }
