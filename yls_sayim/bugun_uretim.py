import frappe


def execute():
    today = frappe.utils.today()
    print(f"=== {today} tarihli tüm üretimler ===\n")

    rows = frappe.get_all("Stock Ledger Entry",
        filters={
            "voucher_type": "Stock Entry",
            "actual_qty": [">", 0],
            "is_cancelled": 0,
            "posting_date": today
        },
        fields=["posting_date", "voucher_no", "item_code", "actual_qty", "warehouse", "batch_no"],
        order_by="creation asc")

    # Voucher tipini al
    enriched = []
    for r in rows:
        se = frappe.get_doc("Stock Entry", r.voucher_no)
        item_name = frappe.db.get_value("Item", r.item_code, "item_name") or r.item_code
        enriched.append({
            "posting_date": r.posting_date,
            "voucher_no": r.voucher_no,
            "voucher_type": se.stock_entry_type,
            "work_order": getattr(se, "work_order", None),
            "item_code": r.item_code,
            "item_name": item_name,
            "actual_qty": r.actual_qty,
            "warehouse": r.warehouse,
            "batch_no": r.batch_no,
        })

    if not enriched:
        print("Bugün için hiç üretim kaydı yok.")
        return

    print(f"{'Saat':<6} {'Stok Fişi':<22} {'Tip':<18} {'Ürün':<10} {'Ürün Adı':<32} {'Miktar':>9} {'İş Emri':<22}")
    print("-" * 130)
    for r in enriched:
        se = frappe.get_doc("Stock Entry", r["voucher_no"])
        saat = str(se.creation.time())[:5] if se.creation else "?"
        wo = r["work_order"] or "-"
        print(f"{saat:<6} {r['voucher_no']:<22} {r['voucher_type']:<18} {r['item_code']:<10} {(r['item_name'] or '')[:31]:<32} {r['actual_qty']:>9.2f} {wo:<22}")

    # Özet gruplanmış
    print("\n=== Ürün Bazında Özet ===\n")
    grp = {}
    for r in enriched:
        key = (r["item_code"], r["item_name"])
        grp.setdefault(key, 0)
        grp[key] += r["actual_qty"]
    for (kod, ad), toplam in sorted(grp.items(), key=lambda x: -x[1]):
        print(f"  {kod:<10} {ad[:40]:<40} {toplam:>9.2f}")
