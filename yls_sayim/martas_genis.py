import frappe


def num(v):
    return float(v or 0)


def execute():
    S = "SM 0003"
    # Purchase Receipt
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.docstatus, pr.status, pr.base_net_total, pr.base_grand_total,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.base_rate
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.supplier = %s ORDER BY pr.posting_date DESC LIMIT 30
        """,
        S, as_dict=True,
    )
    print(f"## ALIŞ İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {r['item_code']} - {r['item_name']} | rate={num(r['base_rate']):,.4f} |")

    # Purchase Order
    po = frappe.db.sql(
        """
        SELECT po.name, po.transaction_date, po.docstatus, po.status, po.base_grand_total
        FROM `tabPurchase Order` po WHERE po.supplier = %s ORDER BY po.transaction_date DESC LIMIT 20
        """,
        S, as_dict=True,
    )
    print(f"\n## SATIN ALMA SİPARİŞLERİ: {len(po)}")
    for r in po:
        print(f"| {r['transaction_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | {num(r['base_grand_total']):,.2f} |")

    # Stock Entries referencing
    # Payment entries
    pe = frappe.db.sql(
        """
        SELECT pe.name, pe.posting_date, pe.docstatus, pe.payment_type, pe.paid_amount, pe.reference_no
        FROM `tabPayment Entry` pe
        WHERE pe.party = %s ORDER BY pe.posting_date DESC LIMIT 20
        """,
        S, as_dict=True,
    )
    print(f"\n## ÖDEME KAYITLARI: {len(pe)}")
    for r in pe:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['payment_type']} | {num(r['paid_amount']):,.2f} | ref={r['reference_no']} |")

    # Genel belge sayısı
    print("\n## GENEL: MARTAŞ tüm tablolar")
    for tbl in ("tabPurchase Invoice", "tabPurchase Receipt", "tabPurchase Order", "tabPayment Entry"):
        try:
            c = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE supplier = %s", S, as_dict=True)[0]["c"] if "Payment" not in tbl else frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE party = %s", S, as_dict=True)[0]["c"]
            print(f"| {tbl} | {c} |")
        except Exception as e:
            print(f"| {tbl} | hata: {e} |")
    return {}