import frappe


def execute():
    # 1) BUR-KUT tedarikçi ID'sini bul
    s = frappe.db.sql("SELECT name, supplier_name FROM `tabSupplier` WHERE supplier_name LIKE '%%BUR-KUT%%' OR supplier_name LIKE '%%BURKUT%%'", as_dict=True)
    print("## BUR-KUT TEDARİKÇİ KAYDI")
    for r in s:
        print(f"| {r['name']} | {r['supplier_name']} |")

    if s:
        sid = s[0]["name"]
        k = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.docstatus, pii.item_code, pii.item_name, pii.qty, pii.net_rate, pii.net_amount
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pi.supplier = %s
            ORDER BY pi.posting_date
            """, sid, as_dict=True)
        print(f"\n## BUR-KUT TÜM ALIMLARI ({sid}): {len(k)}")
        for r in k:
            print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['item_code']} - {r['item_name']} | {r['qty']} @ {r['net_rate']} = {r['net_amount']} |")

    # 2) Diğer ambalaj tedarikçileri de kontrol (SUNSET vs kartona bakıyor muyuz)
    print("\n## KOLİ/KUTU ÜRETİCİSİ TÜM TEDARİKÇİLER")
    for kw in ("AMBALAJ", "KUT", "KARTON", "BURKUT", "SUNSET"):
        t = frappe.db.sql(
            "SELECT name, supplier_name FROM `tabSupplier` WHERE supplier_name LIKE %s LIMIT 10", f"%{kw}%", as_dict=True)
        if t:
            print(f"-- {kw}:")
            for r in t:
                print(f"| {r['name']} | {r['supplier_name']} |")

    # 3) Ambalaj grubu kalemlerin 2026 tüm fatura satırları (hangi tedarikçilerden)
    print("\n## AMBALAJ GRUBU 2026 ALIMLARI (tüm fatura satırları) — özet")
    rows = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, COUNT(*) n, SUM(pii.net_amount) toplam,
               GROUP_CONCAT(DISTINCT pi.supplier_name SEPARATOR ' | ') tedarikciler
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        INNER JOIN `tabItem` i ON i.name = pii.item_code
        WHERE pi.docstatus=1 AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-12-31'
          AND i.item_group = 'AMBALAJ'
        GROUP BY pii.item_code, pii.item_name
        ORDER BY pii.item_code
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name'][:50]} | {r['n']} fatura | {r['toplam']:,.2f} | {r['tedarikciler'][:60]} |")
    return {}