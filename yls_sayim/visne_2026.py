import frappe


def execute():
    today = frappe.utils.today()
    print(f"=== Bugünün tarihi: {today} ===\n")

    # 1. vişne ile ilişkili ürünler
    print("=== Vişne ile ilişkili ürünler ===\n")
    items = frappe.get_all("Item",
        filters={"item_name": ["like", "%vişne%"]},
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc")
    for i in items:
        print(f"  {i.name} | {i.item_name} | {i.stock_uom}")

    # 2. Konserve ile ilişkili ürünler
    print("\n=== Konserve ürünler (ilk 30) ===\n")
    konserve_items = frappe.get_all("Item",
        filters={"item_name": ["like", "%konserve%"]},
        fields=["name", "item_name", "stock_uom"],
        order_by="name asc",
        page_length=30)
    for i in konserve_items:
        print(f"  {i.name} | {i.item_name} | {i.stock_uom}")

    # 3. 2026'da üretilen vişne konserveleri (Stock Entry Manufacture)
    print("\n=== 2026 yılı vişne üretimleri (Stock Entry Manufacture) ===\n")
    visne_items = [i.name for i in items]
    if not visne_items:
        print("Vişne ürünü bulunamadı")
        return

    placeholders = ",".join(["%s"] * len(visne_items))
    query = f"""
        SELECT sle.item_code, i.item_name, i.stock_uom, SUM(sle.actual_qty) AS toplam, COUNT(*) AS islem
        FROM `tabStock Ledger Entry` sle
        JOIN `tabItem` i ON i.name = sle.item_code
        WHERE sle.voucher_type = 'Stock Entry'
          AND sle.posting_date >= '2026-01-01'
          AND sle.posting_date <= '2026-12-31'
          AND sle.actual_qty > 0
          AND sle.is_cancelled = 0
          AND (
            sle.item_code IN ({placeholders})
            OR i.item_name LIKE '%%vişne%%'
          )
        GROUP BY sle.item_code, i.item_name, i.stock_uom
        ORDER BY toplam DESC
    """
    rows = frappe.db.sql(query, tuple(visne_items), as_dict=True)
    if not rows:
        print("2026 yılında vişne üretimi bulunamadı")
        return

    print(f"{'Kod':<14} {'Ürün Adı':<35} {'Toplam':>14} {'Birim':>8} {'İşlem':>6}")
    print("-" * 80)
    grand = 0
    for r in rows:
        print(f"{r.item_code:<14} {(r.item_name or '')[:34]:<35} {r.toplam:>14.2f} {r.stock_uom:>8} {r.islem:>6}")
        grand += r.toplam
    print(f"\nToplam vişne üretimi: {grand:,.2f}")
