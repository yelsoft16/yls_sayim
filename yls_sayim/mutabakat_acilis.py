import frappe


def execute():
    # 1) HM SU item kartı — opening_stock alanı
    print("## HM SU ITEM KARTI")
    it = frappe.db.sql("SELECT name, item_name, opening_stock, valuation_rate, creation FROM `tabItem` WHERE name='HM SU'", as_dict=True)
    for r in it:
        print(f"| {r['name']} | açılış_stok={r['opening_stock']} | değerleme={r['valuation_rate']} | oluşturma={r['creation']} |")

    # 2) 73 farklı kalemin detayı — opening_stock toplamları
    print("\n## FARKLI KALEMLER vs opening_stock")
    rows = frappe.db.sql(
        """
        SELECT t.item_code, t.calc, COALESCE(b.bin_q,0) bin_q, (COALESCE(b.bin_q,0) - t.calc) fark,
               COALESCE(i.opening_stock,0) acilis
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 GROUP BY item_code) t
        LEFT JOIN (SELECT item_code, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY item_code) b
          ON b.item_code = t.item_code
        LEFT JOIN `tabItem` i ON i.name = t.item_code
        WHERE ABS(t.calc - COALESCE(b.bin_q,0)) > 0.0001
        ORDER BY ABS(t.calc - COALESCE(b.bin_q,0)) DESC
        """, as_dict=True)
    print(f"({len(rows)})")
    eslesen = 0
    for r in rows:
        e = "✓ açılış stoğu ile açıklanıyor" if abs(r["fark"] - r["acilis"]) < 0.01 else ""
        if e:
            eslesen += 1
        print(f"| {r['item_code']} | sle={r['calc']:,.2f} | bin={r['bin_q']:,.2f} | fark={r['fark']:,.2f} | açılış={r['acilis']:,.2f} {e} |")
    print(f"\nAçılış stoğu ile açıklanan: {eslesen}/{len(rows)}")

    # 3) Toplam açıklama kontrolü
    tf = sum(r["fark"] for r in rows)
    ta = sum(r["acilis"] for r in rows)
    print(f"| fark toplamı: {tf:,.2f} | açılış toplamı: {ta:,.2f} | açıklanan fark: {ta:,.2f} | kalan: {tf - ta:,.2f}")
    return {}