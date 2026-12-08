import frappe


ITEM_CODES = ("MMV 0001-1", "MMV 0007", "MMV 0004")
START_DATE = "2026-07-01"
END_DATE = "2026-07-31"


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            sle.posting_date,
            sle.posting_time,
            sle.voucher_type,
            sle.voucher_no,
            sle.item_code,
            i.item_name,
            sle.warehouse,
            sle.actual_qty,
            sle.qty_after_transaction,
            sle.stock_value_difference,
            sle.valuation_rate,
            se.stock_entry_type,
            sr.purpose AS reconciliation_purpose
        FROM `tabStock Ledger Entry` sle
        INNER JOIN `tabItem` i ON i.name = sle.item_code
        LEFT JOIN `tabStock Entry` se
            ON sle.voucher_type = 'Stock Entry' AND se.name = sle.voucher_no
        LEFT JOIN `tabStock Reconciliation` sr
            ON sle.voucher_type = 'Stock Reconciliation' AND sr.name = sle.voucher_no
        WHERE sle.is_cancelled = 0
          AND sle.posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND sle.item_code IN %(item_codes)s
          AND sle.actual_qty > 0
        ORDER BY sle.posting_date, sle.posting_time, sle.voucher_type, sle.voucher_no, sle.item_code
        """,
        {"start_date": START_DATE, "end_date": END_DATE, "item_codes": ITEM_CODES},
        as_dict=True,
    )

    print("=== TEMMUZ 2026 | VIŞNE KONSERVESİ POZİTİF STOK HAREKETLERİ ===")
    print("Kapsam: MMV 0001-1 (standart 5/1), MMV 0007 (FURİKON 5/1), MMV 0004 (1/1)")
    print(f"SLE satırı: {len(rows)}")
    print()
    print("TARIH | EVRAK TİPİ | EVRAK NO | STOK TİPİ | KOD | ÜRÜN | DEPO | GİRİŞ (ADET) | SONRAKİ BAKİYE")
    totals = {}
    total_all = 0.0
    for r in rows:
        source = r.stock_entry_type or r.reconciliation_purpose or r.voucher_type
        totals.setdefault((r.item_code, r.item_name, source), 0.0)
        totals[(r.item_code, r.item_name, source)] += float(r.actual_qty or 0)
        total_all += float(r.actual_qty or 0)
        print(
            f"{r.posting_date} | {r.voucher_type} | {r.voucher_no} | {source} | "
            f"{r.item_code} | {r.item_name} | {r.warehouse} | {r.actual_qty:,.3f} | "
            f"{r.qty_after_transaction:,.3f}"
        )

    print()
    print("=== KAYNAK VE ÜRÜN BAZINDA TOPLAM ===")
    print("KOD | ÜRÜN | KAYNAK | GİRİŞ (ADET)")
    for (code, name, source), qty in sorted(totals.items()):
        print(f"{code} | {name} | {source} | {qty:,.3f}")
    print(f"GENEL TOPLAM | | | {total_all:,.3f}")

    # Aynı fişin aynı ürünündeki birden çok pozitif SLE satırı var mı?
    duplicate_groups = frappe.db.sql(
        """
        SELECT voucher_type, voucher_no, item_code, COUNT(*) AS positive_sle_lines,
               SUM(actual_qty) AS total_qty
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0
          AND posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND item_code IN %(item_codes)s
          AND actual_qty > 0
        GROUP BY voucher_type, voucher_no, item_code
        HAVING COUNT(*) > 1
        ORDER BY voucher_type, voucher_no, item_code
        """,
        {"start_date": START_DATE, "end_date": END_DATE, "item_codes": ITEM_CODES},
        as_dict=True,
    )
    print()
    print("=== OLASI ÇİFT SLE KONTROLÜ ===")
    if duplicate_groups:
        for r in duplicate_groups:
            print(f"{r.voucher_type} | {r.voucher_no} | {r.item_code} | satır={r.positive_sle_lines} | toplam={r.total_qty}")
    else:
        print("Aynı evrak + ürün için birden çok pozitif SLE satırı yok.")

    # Sayım fişlerinde normal SLE actual_qty=0 olabileceği için ayrıca kontrol edilir.
    rec_rows = frappe.db.sql(
        """
        SELECT
            sr.posting_date,
            sr.name,
            srd.item_code,
            i.item_name,
            srd.warehouse,
            srd.qty,
            srd.current_qty,
            (srd.qty - srd.current_qty) AS calculated_delta
        FROM `tabStock Reconciliation` sr
        INNER JOIN `tabStock Reconciliation Item` srd ON srd.parent = sr.name
        INNER JOIN `tabItem` i ON i.name = srd.item_code
        WHERE sr.docstatus = 1
          AND sr.posting_date BETWEEN %(start_date)s AND %(end_date)s
          AND srd.item_code IN %(item_codes)s
        ORDER BY sr.posting_date, sr.name, srd.item_code
        """,
        {"start_date": START_DATE, "end_date": END_DATE, "item_codes": ITEM_CODES},
        as_dict=True,
    )
    print()
    print("=== SAYIM FİŞİ KONTROLÜ (AYRI — TOPLAMA DAHİL DEĞİL) ===")
    print("TARIH | SAYIM FİŞİ | KOD | ÜRÜN | DEPO | ESKİ MİKTAR | SAYILAN MİKTAR | HESAPLANAN FARK")
    if rec_rows:
        for r in rec_rows:
            print(
                f"{r.posting_date} | {r.name} | {r.item_code} | {r.item_name} | {r.warehouse} | "
                f"{r.current_qty:,.3f} | {r.qty:,.3f} | {r.calculated_delta:,.3f}"
            )
    else:
        print("Yok")

    return {"positive_sle_total": total_all, "rows": len(rows), "reconciliation_rows": len(rec_rows)}
