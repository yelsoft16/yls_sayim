import frappe


def num(v):
    return float(v or 0)


def execute():
    # HMDV 0002 ve büyük kalemlerin depo kırılımı
    for kod in ("HMDV 0002", "YMM 0018", "HMDV 0001", "MMV 0001-1"):
        it = frappe.db.sql("SELECT name, item_name, stock_uom, item_group FROM `tabItem` WHERE name=%s", kod, as_dict=True)
        if not it:
            print(f"## {kod}: kart yok")
            continue
        print(f"\n## {kod} | {it[0]['item_name']} | birim={it[0]['stock_uom']} | grup={it[0]['item_group']}")
        b = frappe.db.sql(
            "SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s AND (actual_qty!=0 OR stock_value!=0)",
            kod, as_dict=True,
        )
        for x in b:
            print(f"| {x['warehouse']} | {num(x['actual_qty']):,.2f} | {num(x['valuation_rate']):,.4f} | {num(x['stock_value']):,.2f} |")

    # Genel doğrulama: tüm Bin toplamı vs rapor toplamı
    tot = frappe.db.sql(
        """
        SELECT COALESCE(SUM(b.stock_value),0) sv, COALESCE(SUM(b.actual_qty),0) q
        FROM `tabBin` b INNER JOIN `tabWarehouse` w ON w.name=b.warehouse
        WHERE w.is_group=0
        """,
        as_dict=True,
    )[0]
    print(f"\n## TÜM BIN DEĞER TOPLAMI (grup hariç): {num(tot['sv']):,.2f}")

    # Depo bazında bin toplamları
    per = frappe.db.sql(
        """
        SELECT b.warehouse, SUM(b.stock_value) sv, COUNT(*) c
        FROM `tabBin` b INNER JOIN `tabWarehouse` w ON w.name=b.warehouse
        WHERE w.is_group=0 AND (b.actual_qty!=0 OR b.stock_value!=0)
        GROUP BY b.warehouse ORDER BY sv DESC
        """,
        as_dict=True,
    )
    print("\n## DEPO BAZLI (BIN)")
    for p in per:
        print(f"| {p['warehouse']} | {num(p['sv']):,.2f} | {p['c']} satır |")
    return {}