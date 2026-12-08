import frappe
from collections import defaultdict

ITEM_CODE = "MMV 0001-1"
START_DATE = "2026-07-01"
END_DATE = "2026-07-31"


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            se.posting_date,
            se.posting_time,
            se.name AS stock_entry,
            sed.name AS detail_row,
            sed.item_code,
            sed.item_name,
            sed.qty AS production_qty,
            sed.t_warehouse,
            sed.serial_and_batch_bundle AS bundle,
            COALESCE(sabbe.batch_no, sed.batch_no) AS batch_no,
            COALESCE(sabbe.qty, sed.qty) AS batch_qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        LEFT JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sed.serial_and_batch_bundle
        LEFT JOIN `tabSerial and Batch Entry` sabbe ON sabbe.parent = sabb.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND sed.item_code = %(item_code)s
          AND sed.t_warehouse IS NOT NULL
        ORDER BY se.posting_date, se.posting_time, se.name, sabbe.idx
        """,
        {"start_date": START_DATE, "end_date": END_DATE, "item_code": ITEM_CODE},
        as_dict=True,
    )

    by_document = defaultdict(list)
    for r in rows:
        by_document[(str(r.posting_date), r.stock_entry)].append(r)

    print("=== TEMMUZ 2026 | STANDART VİŞNE KONSERVESİ 5/1 — PARTİ DETAY RAPORU ===")
    print("TARİH | EVRAK NO | PARTİ NO | PARTİ MİKTARI | EVRAK TOPLAMI | HEDEF DEPO")

    total = 0.0
    daily = defaultdict(float)
    batch_count = 0
    multi_docs = []
    for (posting_date, stock_entry), entries in by_document.items():
        doc_qty = float(entries[0].production_qty or 0)
        allocated_qty = sum(float(x.batch_qty or 0) for x in entries)
        total += doc_qty
        daily[posting_date] += doc_qty
        batch_count += len(entries)
        if len(entries) > 1:
            multi_docs.append((stock_entry, doc_qty, allocated_qty))
        for r in entries:
            print(
                f"{posting_date} | {stock_entry} | {r.batch_no or 'PARTİ BİLGİSİ YOK'} | "
                f"{float(r.batch_qty or 0):,.3f} | {doc_qty:,.3f} | {r.t_warehouse}"
            )

    print("\n=== GÜNLÜK ÜRETİM TOPLAMI ===")
    print("TARİH | ADET")
    for posting_date, qty in sorted(daily.items()):
        print(f"{posting_date} | {qty:,.3f}")

    print("\n=== KONTROL ÖZETİ ===")
    print(f"Üretim stok fişi: {len(by_document)}")
    print(f"Parti satırı: {batch_count}")
    print(f"Toplam üretim: {total:,.3f} adet")
    print(f"Çoklu partili fiş: {len(multi_docs)}")
    for stock_entry, doc_qty, allocated_qty in multi_docs:
        print(f"Çoklu parti | {stock_entry} | fiş={doc_qty:,.3f} | partilere dağıtılan={allocated_qty:,.3f}")

    return {
        "production_entries": len(by_document),
        "batch_lines": batch_count,
        "total_qty": total,
        "multi_batch_entries": len(multi_docs),
    }
