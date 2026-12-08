import frappe


def execute():
    # 1) PEKTİN içeren tüm item kartları (varyantlı yazımlar dahil)
    print("## 'PEKTİN/PEKTIN/PECTIN' ITEM KARTLARI")
    items = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%PEKT%%' OR item_name LIKE '%%PECT%%' OR name LIKE '%%PEKT%%'
        ORDER BY name
        """, as_dict=True)
    for i in items:
        print(f"| {i['name']} | {i['item_name']} | {i['item_group']} | {i['stock_uom']} | pasif={i['disabled']} |")
    if not items:
        print("(eşleşme yok)")

    # 2) Alım faturaları (onaylı) — bu item'larla
    kodlar = [i["name"] for i in items]
    if kodlar:
        print("\n## 2026 ALIM FATURA SATIRLARI (onaylı)")
        rows = frappe.db.sql(
            """
            SELECT pi.name AS fatura, pi.posting_date, pi.supplier, pi.supplier_name,
                   pi.bill_no, pi.status, pii.item_code, pii.item_name,
                   pii.qty, pii.uom, pii.rate, pii.net_rate, pii.amount, pii.net_amount, pi.currency,
                   pi.total, pi.grand_total,
                   (SELECT GROUP_CONCAT(DISTINCT pi2.name) FROM `tabPurchase Invoice` pi2 WHERE pi2.name=pi.name) x
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pi.docstatus = 1
              AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-12-31'
              AND pii.item_code IN %(k)s
            ORDER BY pi.posting_date, pi.name
            """, {"k": kodlar}, as_dict=True)
        print(f"satır sayısı: {len(rows)}")
        for r in rows:
            print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name'] or r['supplier']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['net_rate']} {r['currency']} = {r['net_amount']} |")
        # özet
        from collections import defaultdict
        oz = defaultdict(lambda: [0, 0.0])
        for r in rows:
            oz[r["fatura"]][0] += 1
            oz[r["fatura"]][1] += float(r["net_amount"] or 0)
        print(f"\n## FATURA ÖZETİ ({len(oz)} fatura)")
        for f, (n, t) in sorted(oz.items()):
            print(f"| {f} | {n} satır | {t:,.2f} |")

    # 3) Faturasız giriş kontrolü: bu itemların tüm stok hareketleri
    if kodlar:
        print("\n## TÜM STOK HAREKETLERİ (fatura dışı giriş var mı?)")
        sle = frappe.db.sql(
            """
            SELECT item_code, voucher_type, voucher_no, posting_date, actual_qty, incoming_rate, warehouse
            FROM `tabStock Ledger Entry`
            WHERE item_code IN %(k)s AND posting_date >= '2026-01-01'
            ORDER BY posting_date LIMIT 50
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(sle)})")
        for r in sle:
            print(f"| {r['posting_date']} | {r['item_code']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']} @ {r['incoming_rate']} | {r['warehouse']} |")
    return {}