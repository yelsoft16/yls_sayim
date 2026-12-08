import frappe


def num(v):
    return float(v or 0)


def execute():
    # Kart ara
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%%KESTANE%%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("## KESTANE KARTLARI")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    kodlar = tuple(k["name"] for k in kart) or ("__yok__",)

    # Faturalar
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(k)s OR pii.item_name LIKE '%%KESTANE%%'
        ORDER BY pi.posting_date DESC, pi.name DESC
        """,
        {"k": kodlar},
        as_dict=True,
    )
    print(f"\n## KESTANE FATURA SATIRLARI: {len(rows)}")
    print("| Tarih | Fatura | ds | Tedarikçi | Kalem | Miktar | Birim Fiyat | Tutar |")
    print("|---|---|---|---|---|---:|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # İrsaliyeler
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name, pr.docstatus,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.base_rate
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code IN %(k)s OR pri.item_name LIKE '%%KESTANE%%'
        ORDER BY pr.posting_date DESC
        """,
        {"k": kodlar},
        as_dict=True,
    )
    print(f"\n## KESTANE İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['irsaliye']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | rate={num(r['base_rate']):,.4f} |")
    return {}