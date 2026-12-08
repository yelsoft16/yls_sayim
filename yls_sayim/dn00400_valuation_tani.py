import frappe


def execute():
    name = "MAT-STE-2026-00400"
    if not frappe.db.exists("Stock Entry", name):
        print(f"SONUC|BULUNAMADI|{name}")
        return

    doc = frappe.get_doc("Stock Entry", name)
    print(f"BELGE|{doc.name}|status={doc.docstatus}|amac={doc.purpose}|post={doc.posting_date} {doc.posting_time}|is_emri={doc.work_order or '-'}|modified={doc.modified}")
    print("SATIR|KOD|AD|MIKTAR|KAYNAK|HEDEF|BASIC_RATE|BASIC_AMOUNT|ALLOW_ZERO|BATCH|BUNDLE")
    for r in doc.items:
        print(
            f"{r.idx}|{r.item_code}|{r.item_name}|{r.qty}|{r.s_warehouse or '-'}|{r.t_warehouse or '-'}|"
            f"{r.basic_rate}|{r.basic_amount}|{r.allow_zero_valuation_rate}|{r.batch_no or '-'}|{r.serial_and_batch_bundle or '-'}"
        )

    candidates = [r for r in doc.items if r.item_code in ("YHM.0032", "YHM 0032", "YHM0032") or "GLİSER" in (r.item_name or "").upper()]
    print("\nSORUNLU_KALEM_SAYISI|" + str(len(candidates)))
    for r in candidates:
        item = frappe.get_doc("Item", r.item_code)
        print(f"SORUNLU|{r.idx}|{r.item_code}|{r.item_name}|qty={r.qty}|source={r.s_warehouse}|basic_rate={r.basic_rate}|allow_zero={r.allow_zero_valuation_rate}|item_zero={item.allow_zero_valuation_rate}|item_rate={item.valuation_rate}|batch={item.has_batch_no}")
        print("BIN")
        for b in frappe.get_all("Bin", filters={"item_code": r.item_code}, fields=["warehouse", "actual_qty", "stock_value", "valuation_rate"]):
            print(f"{b.warehouse}|qty={b.actual_qty}|value={b.stock_value}|rate={b.valuation_rate}")
        print("SON_ONAYLI_SLE")
        sles = frappe.db.sql(
            """
            SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
                   incoming_rate, outgoing_rate, valuation_rate, stock_value_difference,
                   qty_after_transaction, stock_value, is_cancelled
            FROM `tabStock Ledger Entry`
            WHERE item_code=%s
            ORDER BY posting_datetime DESC, creation DESC LIMIT 25
            """, (r.item_code,), as_dict=True)
        for x in sles:
            print(f"{x.posting_date} {x.posting_time}|{x.voucher_type} {x.voucher_no}|{x.warehouse}|qty={x.actual_qty}|in={x.incoming_rate}|out={x.outgoing_rate}|rate={x.valuation_rate}|diff={x.stock_value_difference}|after={x.qty_after_transaction}|value={x.stock_value}|iptal={x.is_cancelled}")

    scripts = frappe.get_all("Server Script", filters={"reference_doctype": "Stock Entry", "disabled": 0}, fields=["name", "script"])
    print("\nAKTIF_SERVER_SCRIPT")
    for s in scripts:
        print(f"{s.name}|{' '.join((s.script or '').split())}")
    print("TANI_TAMAMLANDI|Salt-okuma; belge veya ürün değişmedi.")
