import frappe


def execute():
    print("=== YMV 0002 Stok Durumu ===\n")

    # Tüm depolar
    bins = frappe.get_all("Bin",
        filters={"item_code": "YMV 0002", "actual_qty": ["!=", 0]},
        fields=["warehouse", "actual_qty"])
    if bins:
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"  {wh}: {b.actual_qty:,.2f} Kg")
    else:
        print("  Stok yok (tüm depolar sıfır)")

    # Sevkiyat
    bin_sevkiyat = frappe.db.get_value("Bin", {"item_code": "YMV 0002", "warehouse": "Sevkiyat - FURISAN"}, "actual_qty") or 0
    print(f"\nSevkiyat detay: {bin_sevkiyat:,.2f} Kg")

    # 00279 ters kayıt
    print("\n=== 00279 Ters Kayıt ===")
    d = frappe.get_doc("Stock Entry", "MAT-STE-2026-00279")
    print(f"  docstatus: {d.docstatus}")
    for r in d.items:
        wh = (r.t_warehouse or r.s_warehouse or '').replace(' - FURISAN', '')
        print(f"  {r.item_code} | {r.qty} | {wh} | batch={r.batch_no}")
