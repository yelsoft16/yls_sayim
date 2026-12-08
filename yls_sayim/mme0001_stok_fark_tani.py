import frappe


ITEM = "MME 0001"


def execute():
    item_name = frappe.db.get_value("Item", ITEM, "item_name")
    print(f"URUN|{ITEM}|{item_name}")

    bins = frappe.get_all(
        "Bin",
        filters={"item_code": ITEM},
        fields=["warehouse", "actual_qty", "reserved_qty", "stock_value", "valuation_rate", "projected_qty"],
        order_by="actual_qty desc",
    )
    print("BIN_DURUMU")
    total = 0.0
    for b in bins:
        total += float(b.actual_qty)
        print(f"BIN|{b.warehouse}|actual={b.actual_qty}|reserved={b.reserved_qty}|projected={b.projected_qty}|value={b.stock_value}|rate={b.valuation_rate}")
    print(f"BIN_TOPLAM|{total}")

    # Son stok hareketleri (SLE) — batch bazında son 40 kayıt
    moves = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.posting_time, sle.voucher_type, sle.voucher_no,
               sle.warehouse, sle.actual_qty, sle.qty_after_transaction, sle.batch_no
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code=%(item)s
        ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC
        LIMIT 40
        """,
        {"item": ITEM},
        as_dict=True,
    )
    print("SON_SLE")
    for m in moves:
        print(
            f"SLE|{m.posting_date} {m.posting_time}|{m.voucher_type}|{m.voucher_no}|"
            f"depo={m.warehouse}|qty={m.actual_qty}|sonra={m.qty_after_transaction}|batch={m.batch_no or '-'}"
        )

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
