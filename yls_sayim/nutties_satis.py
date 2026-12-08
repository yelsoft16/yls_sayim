import frappe


def execute():
    M = "AN 0015"

    # 1) Satış Faturaları (onaylı)
    print(f"## SATIŞ FATURALARI ({M} - NUTTİES)")
    si = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.docstatus, si.status, si.grand_total, si.net_total, si.currency,
               si.is_return
        FROM `tabSales Invoice` si
        WHERE si.customer = %s
        ORDER BY si.posting_date
        """, M, as_dict=True)
    print(f"({len(si)})")
    for r in si:
        ret = " (İADE)" if r["is_return"] else ""
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | net={r['net_total']} | {r['currency']}{ret} |")

    # 2) Fatura satır detayı
    print("\n## FATURA SATIRLARI")
    items = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.docstatus, sii.item_code, sii.item_name, sii.qty, sii.uom, sii.net_rate, sii.net_amount
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE si.customer = %s
        ORDER BY si.posting_date, si.name, sii.idx
        """, M, as_dict=True)
    print(f"({len(items)})")
    for r in items:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['net_rate']} = {r['net_amount']} |")

    # 3) Sevk İrsaliyeleri
    print("\n## SEVK İRSALİYELERİ (Delivery Note)")
    dn = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.docstatus, dn.status, dn.grand_total, dn.currency, dn.is_return
        FROM `tabDelivery Note` dn
        WHERE dn.customer = %s
        ORDER BY dn.posting_date
        """, M, as_dict=True)
    print(f"({len(dn)})")
    for r in dn:
        ret = " (İADE)" if r["is_return"] else ""
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | {r['grand_total']} {r['currency']}{ret} |")

    # 4) Satış Siparişleri
    print("\n## SATIŞ SİPARİŞLERİ (Sales Order)")
    so = frappe.db.sql(
        """
        SELECT so.name, so.transaction_date, so.docstatus, so.status, so.grand_total, so.currency
        FROM `tabSales Order` so
        WHERE so.customer = %s
        ORDER BY so.transaction_date
        """, M, as_dict=True)
    print(f"({len(so)})")
    for r in so:
        print(f"| {r['transaction_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | {r['grand_total']} {r['currency']} |")

    # 5) Özet toplamlar
    print("\n## ÖZET")
    toplam = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(grand_total) gt, SUM(net_total) nt, MIN(posting_date) ilk, MAX(posting_date) son
        FROM `tabSales Invoice` WHERE customer=%s AND docstatus=1
        """, M, as_dict=True)[0]
    print(f"onaylı fatura: {toplam['n']} | ilk: {toplam['ilk']} | son: {toplam['son']}")
    print(f"grand_total: {toplam['gt']} | net_total: {toplam['nt']}")
    return {}