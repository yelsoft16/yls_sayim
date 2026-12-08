import frappe


def execute():
    M = "AN 0015"

    # 1) Fatura tam detay (KDV, ödeme durumu, vade)
    print("## FATURA TAM DETAY: ACC-SINV-2026-00006")
    si = frappe.db.sql(
        """
        SELECT name, posting_date, due_date, status, net_total, total_taxes_and_charges, grand_total,
               rounded_total, outstanding_amount, currency, is_pos, po_no, customer_name, territory,
               cost_center, project, remarks, docstatus
        FROM `tabSales Invoice` WHERE name='ACC-SINV-2026-00006'
        """, as_dict=True)
    for r in si:
        for k, v in r.items():
            if v not in (None, "", 0, 0.0):
                print(f"| {k} = {v} |")

    # 2) Ödeme kayıtları (Payment Entry)
    print("\n## ÖDEMELER")
    pe = frappe.db.sql(
        """
        SELECT pe.name, pe.posting_date, pe.docstatus, pe.payment_type, pe.paid_amount, pe.received_amount, pe.status, pe.mode_of_payment, pe.reference_no
        FROM `tabPayment Entry` pe
        WHERE pe.party_type='Customer' AND pe.party=%s
        ORDER BY pe.posting_date
        """, M, as_dict=True)
    print(f"({len(pe)})")
    for r in pe:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['payment_type']} | {r['paid_amount']} | {r['status']} | {r['mode_of_payment']} |")

    # 3) Sevk irsaliyesi satır detayı
    print("\n## İRSALİYE SATIRLARI (MAT-DN-2026-00007)")
    dn = frappe.db.sql(
        """
        SELECT dni.item_code, dni.item_name, dni.qty, dni.uom, dni.rate, dni.amount, dni.warehouse
        FROM `tabDelivery Note Item` dni WHERE dni.parent='MAT-DN-2026-00007'
        """, as_dict=True)
    for r in dn:
        print(f"| {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['rate']} = {r['amount']} | depo={r['warehouse']} |")

    # 4) Sipariş satır detayı
    print("\n## SİPARİŞ SATIRLARI (SAL-ORD-2026-00006)")
    so = frappe.db.sql(
        """
        SELECT soi.item_code, soi.item_name, soi.qty, soi.uom, soi.rate, soi.amount, soi.delivered_qty, soi.billed_amt
        FROM `tabSales Order Item` soi WHERE soi.parent='SAL-ORD-2026-00006'
        """, as_dict=True)
    for r in so:
        print(f"| {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} @ {r['rate']} = {r['amount']} | teslim={r['delivered_qty']} | faturalanan={r['billed_amt']} |")

    # 5) Müşteri kartı detayı
    print("\n## MÜŞTERİ KARTI")
    c = frappe.db.sql(
        "SELECT name, customer_name, customer_group, territory, disabled, default_currency, tax_id FROM `tabCustomer` WHERE name=%s",
        M, as_dict=True)
    for r in c:
        print(f"| {r['name']} | {r['customer_name']} | grup={r['customer_group']} | {r['territory']} | para={r['default_currency']} | vergi={r['tax_id']} |")

    # 6) Başka satış belgesi türleri: Quotation, Sales Order (tüm docstatus)
    print("\n## DİĞER BELGELER")
    q = frappe.db.sql("SELECT name, transaction_date, docstatus, status, grand_total FROM `tabQuotation` WHERE party_name=%s ORDER BY transaction_date", M, as_dict=True)
    print(f"Teklif: {len(q)}")
    for r in q:
        print(f"| {r['transaction_date']} | {r['name']} | ds={r['docstatus']} | {r['status']} | {r['grand_total']} |")

    # 7) Aynı isimli başka müşteri kartı var mı (mükerrer kontrol)
    print("\n## MÜKERRER KART KONTROLÜ")
    d = frappe.db.sql(
        "SELECT name, customer_name FROM `tabCustomer` WHERE customer_name LIKE '%%NUTT%%' OR customer_name LIKE '%%NUTİ%%'", as_dict=True)
    print(f"({len(d)})")
    for r in d:
        print(f"| {r['name']} | {r['customer_name']} |")

    # 8) İletişim bilgisi
    print("\n## İLETİŞİM")
    con = frappe.db.sql("SELECT name, first_name, last_name, email_id, phone, mobile_no FROM `tabContact` WHERE name IN (SELECT parent FROM `tabDynamic Link` WHERE link_doctype='Customer' AND link_name=%s)", M, as_dict=True)
    for r in con:
        print(f"| {r} |")
    return {}