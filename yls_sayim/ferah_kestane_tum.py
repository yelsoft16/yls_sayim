import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Tedarikçi kartları
    sup = frappe.db.sql(
        "SELECT name, supplier_name, disabled FROM `tabSupplier` WHERE supplier_name LIKE '%%FERAH%%' OR supplier_name LIKE '%%KESTANE%%' ORDER BY name",
        as_dict=True)
    print("## TEDARİKÇİ KARTLARI")
    for s in sup:
        print(f"| {s['name']} | {s['supplier_name']} | pasif={s['disabled']} |")
    kodlar = tuple(s["name"] for s in sup) or ("__yok__",)

    # 2) Bu tedarikçilerin TÜM faturaları (tüm docstatus)
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.status, pi.bill_no, pi.bill_date,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pi.is_return, pi.currency
        FROM `tabPurchase Invoice` pi
        WHERE pi.supplier IN %(k)s
        ORDER BY pi.posting_date
        """, {"k": kodlar}, as_dict=True)
    print(f"\n## FATURA BAŞLIKLARI: {len(pi)}")
    for r in pi:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | bill={r['bill_no'] or '-'} | net={num(r['base_net_total']):,.2f} | kdv={num(r['base_total_taxes_and_charges']):,.2f} | dahil={num(r['base_grand_total']):,.2f} | iade={r['is_return']} |")

    # 3) Fatura satırları
    print(f"\n## FATURA SATIRLARI")
    for r in pi:
        items = frappe.db.sql(
            """SELECT idx, item_code, item_name, qty, uom, net_rate, net_amount, base_net_rate, base_net_amount, description
            FROM `tabPurchase Invoice Item` WHERE parent=%s ORDER BY idx""", r["name"], as_dict=True)
        print(f"\n### {r['name']} | {r['posting_date']} | ds={r['docstatus']}")
        for i in items:
            print(f"| {i['item_code']} - {i['item_name']} | {num(i['qty']):,.2f} {i['uom']} | net_rate={num(i['net_rate']):,.4f} | net_amt={num(i['net_amount']):,.2f} | base_net_amt={num(i['base_net_amount']):,.2f} | {str(i['description'] or '')[:60]} |")

    # 4) İrsaliyeler
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.docstatus, pr.status, pri.item_code, pri.item_name, pri.qty, pri.uom, pri.rate
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.supplier IN %(k)s ORDER BY pr.posting_date
        """, {"k": kodlar}, as_dict=True)
    print(f"\n## İRSALİYELER: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['uom']} | rate={num(r['rate']):,.4f} |")

    # 5) Ödemeler
    pe = frappe.db.sql(
        "SELECT posting_date, name, docstatus, paid_amount, status FROM `tabPayment Entry` WHERE party IN %(k)s ORDER BY posting_date",
        {"k": kodlar}, as_dict=True)
    print(f"\n## ÖDEMELER: {len(pe)}")
    for r in pe:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {num(r['paid_amount']):,.2f} | {r['status']} |")
    return {}