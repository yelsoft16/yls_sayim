import frappe


def execute():
    se = frappe.get_doc("Stock Entry", "MAT-STE-2026-00345")
    print(f"FIS|{se.name}|docstatus={se.docstatus}|purpose={se.purpose}|is_emri={se.work_order}")
    print("SATIR|KOD|AD|QTY|KAYNAK|HEDEF|RATE|BASIC_AMOUNT|SIFIR_DEGERLEME|BATCH|BUNDLE")
    for r in se.items:
        if r.item_code in ("AMB 0086", "AMB 00075", "AMB 00017", "MMŞ 0005"):
            print(
                f"{r.idx}|{r.item_code}|{r.item_name}|{r.qty}|{r.s_warehouse or '-'}|{r.t_warehouse or '-'}|"
                f"{r.basic_rate}|{r.basic_amount}|{r.allow_zero_valuation_rate}|{r.batch_no or '-'}|{r.serial_and_batch_bundle or '-'}"
            )

    print("\nURUN|KOD|PASIF|STOK_UOM|VAL_YONTEMI|SIFIR_DEGERLEME_CUSTOM")
    for code in ("AMB 0086", "AMB 00075", "AMB 00017", "MMŞ 0005"):
        item = frappe.get_doc("Item", code)
        fields = item.as_dict()
        matching = {k: v for k, v in fields.items() if "valuation" in k.lower() or "deger" in k.lower()}
        print(f"{code}|pasif={item.disabled}|uom={item.stock_uom}|method={item.valuation_method}|ek_alanlar={matching}")

    print("\nBIN|AMB_0086")
    for b in frappe.get_all("Bin", filters={"item_code": "AMB 0086"}, fields=["warehouse", "actual_qty", "stock_value", "valuation_rate"]):
        print(f"{b.warehouse}|qty={b.actual_qty}|value={b.stock_value}|rate={b.valuation_rate}")

    print("\nAMB0086 SON ONAYLI STOK HAREKETLERI")
    rows = frappe.db.sql("""
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, valuation_rate, stock_value_difference, qty_after_transaction,
               stock_value, is_cancelled
        FROM `tabStock Ledger Entry`
        WHERE item_code='AMB 0086'
        ORDER BY posting_datetime DESC, creation DESC LIMIT 20
    """, as_dict=True)
    for x in rows:
        print(f"{x.posting_date} {x.posting_time}|{x.voucher_type} {x.voucher_no}|{x.warehouse}|qty={x.actual_qty}|rate={x.valuation_rate}|diff={x.stock_value_difference}|after={x.qty_after_transaction}|value={x.stock_value}|iptal={x.is_cancelled}")

    print("\nSERVER_SCRIPT")
    for s in frappe.get_all("Server Script", filters={"reference_doctype": "Stock Entry", "disabled": 0}, fields=["name", "script_type", "script"]):
        print(f"{s.name}|{s.script_type}|{s.script}")

    print("\nKontrol tamamlandi.")
