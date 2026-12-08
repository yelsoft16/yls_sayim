import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) KESTANE geçen tedarikçiler
    sup = frappe.db.sql(
        "SELECT name, supplier_name FROM `tabSupplier` WHERE supplier_name LIKE '%%KESTANE%%'",
        as_dict=True,
    )
    print(f"## KESTANE TEDARİKÇİLERİ: {len(sup)}")
    for s in sup:
        print(f"| {s['name']} | {s['supplier_name']} |")

    # 2) Bu tedarikçilerin TÜM faturaları
    if sup:
        sk = tuple(s["name"] for s in sup)
        pi = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pi.docstatus, pi.bill_no,
                   pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pi.supplier IN %(s)s
            ORDER BY pi.posting_date DESC
            """,
            {"s": sk}, as_dict=True,
        )
        print(f"\n## KESTANE TEDARİKÇİLERİNİN FATURALARI: {len(pi)}")
        for r in pi:
            print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # 3) Açıklama bazlı arama
    d = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pi.docstatus,
               pii.item_code, pii.item_name, pii.description, pii.stock_qty, pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.description LIKE '%%KESTANE%%' OR pii.description LIKE '%%ŞEKERLEM%%'
        ORDER BY pi.posting_date DESC LIMIT 20
        """,
        as_dict=True,
    )
    print(f"\n## AÇIKLAMADA KESTANE/ŞEKERLEME: {len(d)}")
    for r in d:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {str(r['description'] or '')[:60]} |")

    # 4) MMK 0009 ve 0010 için satış/iade faturaları da kontrol (ticari mal olarak satın alınmış olabilir mi)
    for kod in ("MMK 0009", "MMK 0010", "MMK 0038"):
        pi2 = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pii.stock_qty, pii.base_rate, pi.docstatus
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pii.item_code = %s ORDER BY pi.posting_date DESC
            """,
            kod, as_dict=True,
        )
        print(f"\n{kod} alış faturası: {len(pi2)}")
        for r in pi2:
            print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {num(r['stock_qty']):,.2f} | {num(r['base_rate']):,.4f} |")

    # 5) Sales Invoice'da MMK 0009 (iade vb.)
    sv = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.customer_name, si.is_return, sii.qty, sii.rate, si.docstatus
        FROM `tabSales Invoice Item` sii
        INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE sii.item_code = 'MMK 0009' AND si.docstatus = 1
        ORDER BY si.posting_date DESC LIMIT 10
        """,
        as_dict=True,
    )
    print(f"\n## MMK 0009 SATIŞ FATURALARI (son 10): {len(sv)}")
    for r in sv:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name']} | iade={r['is_return']} | {num(r['qty']):,.2f} | {num(r['rate']):,.4f} |")
    return {}