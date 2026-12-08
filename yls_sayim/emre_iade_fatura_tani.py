import frappe


SI = "ACC-SINV-2026-00176-1"


def execute():
    si = frappe.get_doc("Sales Invoice", SI)
    print(
        f"SI|{si.name}|date={si.posting_date}|docstatus={si.docstatus}|customer={si.customer}|{si.customer_name}"
        f"|is_return={si.is_return}|return_against={si.return_against or '-'}|"
        f"update_stock={si.update_stock}"
    )
    for r in si.items:
        print(
            f"  ITEM|item={r.item_code}|qty={r.qty}|rate={r.rate}|has_batch="
            f"{frappe.db.get_value('Item', r.item_code, 'has_batch_no')}|"
            f"bundle={r.serial_and_batch_bundle or '-'}|batch={r.batch_no or '-'}|"
            f"dn={r.delivery_note or '-'}|so={r.sales_order or '-'}|return_qty={r.return_qty if hasattr(r,'return_qty') else '-'}"
        )

    # Ürünün parti stok durumu
    print("MMK0016_STOK")
    bins = frappe.get_all("Bin", filters={"item_code": "MMK 0016"}, fields=["warehouse", "actual_qty"])
    for b in bins:
        print(f"  BIN|{b.warehouse}|actual={b.actual_qty}")

    # Stok Ayarları
    ss = frappe.get_single("Stock Settings")
    print(f"STOCK_SETTINGS|allow_negative_stock={ss.allow_negative_stock}|use_naming_series={ss.use_naming_series}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")