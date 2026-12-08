import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) MMK 0009 detayı + item group
    it = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled, is_stock_item, description
        FROM `tabItem` WHERE name = 'MMK 0009'
        """,
        as_dict=True,
    )
    print("## MMK 0009 KART DETAYI")
    for r in it:
        print(f"| {r['name']} | {r['item_name']} | {r['stock_uom']} | {r['item_group']} | pasif={r['disabled']} | stoklu={r['is_stock_item']} |")

    # 2) Ticari Mal grubu var mı
    groups = frappe.db.sql("SELECT name FROM `tabItem Group` WHERE name LIKE '%%TİCAR%%' OR name LIKE '%%TICAR%%'", as_dict=True)
    print(f"\n## TİCARİ MAL GRUPLARI: {[g['name'] for g in groups]}")

    # 3) MMK 0009 faturaları (kod bazlı, tüm docstatus)
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
               pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code = 'MMK 0009'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## MMK 0009 FATURALARI (tüm docstatus): {len(pi)}")
    for r in pi:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | bill={r['bill_no'] or '-'} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # 4) Ticari mal grubundaki tüm kestane ürünleri ve faturaları
    if groups:
        gnames = tuple(g["name"] for g in groups)
        items = frappe.db.sql(
            "SELECT name, item_name, item_group FROM `tabItem` WHERE item_group IN %(g)s AND item_name LIKE '%%KESTANE%%'",
            {"g": gnames}, as_dict=True,
        )
        print(f"\n## TİCARİ MAL GRUBUNDA KESTANE ÜRÜNLERİ: {len(items)}")
        for i in items:
            print(f"| {i['name']} | {i['item_name']} | {i['item_group']} |")
        if items:
            ks = tuple(i["name"] for i in items)
            pi2 = frappe.db.sql(
                """
                SELECT pi.posting_date, pi.name, pi.supplier_name, pi.docstatus, pii.item_code, pii.item_name,
                       pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
                FROM `tabPurchase Invoice Item` pii
                INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
                WHERE pii.item_code IN %(k)s
                ORDER BY pi.posting_date DESC
                """,
                {"k": ks}, as_dict=True,
            )
            print(f"\n## TİCARİ KESTANE FATURALARI: {len(pi2)}")
            for r in pi2:
                print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # 5) MMK 0009 irsaliye ve SLE
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.supplier_name, pr.docstatus, pri.stock_qty, pri.base_rate
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code = 'MMK 0009' ORDER BY pr.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## MMK 0009 İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {num(r['stock_qty']):,.2f} | {num(r['base_rate']):,.4f} |")

    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.incoming_rate, sle.warehouse, sle.is_cancelled
        FROM `tabStock Ledger Entry` sle WHERE sle.item_code = 'MMK 0009'
        ORDER BY sle.posting_date, sle.posting_time
        """,
        as_dict=True,
    )
    print(f"\n## MMK 0009 STOK HAREKETLERİ: {len(sle)}")
    for s in sle:
        print(f"| {s['posting_date']} | {s['voucher_type']} | {s['voucher_no']} | {num(s['actual_qty']):,.2f} | giriş={num(s['incoming_rate']):,.4f} | {s['warehouse']} | iptal={s['is_cancelled']} |")
    return {}