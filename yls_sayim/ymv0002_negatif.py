import frappe

KOD = "YMV 0002"


def execute():
    print("NOW|", frappe.utils.now())
    print("ITEM|", frappe.db.get_value("Item", KOD, ["item_name", "stock_uom", "item_group",
        "has_batch_no", "is_stock_item"], as_dict=True))
    print("BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code=%s ORDER BY warehouse""", KOD, as_dict=True))
    rows = frappe.db.sql("""SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse,
        actual_qty, qty_after_transaction, is_cancelled, creation
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date, posting_time, creation""", KOD, as_dict=True)
    print("SLE_SAYI|", len(rows))
    ilk_neg = None
    for r in rows:
        q = float(r["qty_after_transaction"] or 0)
        if q < 0 and ilk_neg is None:
            ilk_neg = r
    print("ILK_NEGATIF|", dict(ilk_neg) if ilk_neg else "yok")
    if ilk_neg:
        print("== ILK NEGATIFE GECIS (onceki 3 + negatif ve sonraki 3 satir) ==")
        idx = rows.index(ilk_neg)
        for r in rows[max(0, idx - 3): idx + 4]:
            print("   SLE|", {k: r[k] for k in ("posting_date", "posting_time", "voucher_type",
                "voucher_no", "warehouse", "actual_qty", "qty_after_transaction")})
    print("== SON 8 HAREKET ==")
    for r in rows[-8:]:
        print("SON|", {k: r[k] for k in ("posting_date", "voucher_type", "voucher_no", "warehouse",
            "actual_qty", "qty_after_transaction")})
    print("NEGATIF_GUNLER|", frappe.db.sql("""SELECT posting_date, MIN(qty_after_transaction) en_dusuk,
        MAX(qty_after_transaction) en_yuksek, COUNT(*) n FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 GROUP BY posting_date
        HAVING MIN(qty_after_transaction) < 0 ORDER BY posting_date""", KOD, as_dict=True))