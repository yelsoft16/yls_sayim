import frappe


def execute():
    print("=== İlgili tüm Stock Reconciliation'ları bul ===\n")

    recos = frappe.get_all("Stock Reconciliation",
        filters={"docstatus": 1, "posting_date": ["between", ["2026-07-08", "2026-12-31"]]},
        fields=["name", "posting_date", "purpose"],
        order_by="posting_date asc")

    for r in recos:
        # İçindeki ürünleri kontrol et
        items = frappe.get_all("Stock Reconciliation Item", filters={"parent": r.name}, fields=["item_code", "qty", "warehouse"])
        vişne_items = [i for i in items if "VİŞNE" in (i.item_code or "").upper() or "VİŞNE" in (i.warehouse or "").upper() or i.item_code in ("MMV 0002", "MMV 0003", "YMV 0002")]
        if vişne_items:
            print(f"\n{r.name} | {r.posting_date} | purpose: {r.purpose}")
            for i in vişne_items:
                print(f"  {i.item_code} | {i.qty} | {i.warehouse}")

    # Şu anki durum
    print("\n=== Şu anki aktif fişler ===\n")
    for fn in ["MAT-STE-2026-00150", "MAT-STE-2026-00277", "MAT-RECO-2026-00094", "MAT-RECO-2026-00096"]:
        try:
            d = frappe.get_doc("Stock Entry" if "STE" in fn else "Stock Reconciliation", fn)
            print(f"  {fn}: docstatus={d.docstatus}")
        except Exception as e:
            print(f"  {fn}: {e}")
