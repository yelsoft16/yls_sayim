import frappe


def execute():
    # 1) Silinen belgelerde NUTT
    print("## SİLİNEN BELGELERDE NUTT")
    d = frappe.db.sql(
        "SELECT deleted_name, deleted_doctype, creation FROM `tabDeleted Document` WHERE data LIKE '%%NUTT%%' ORDER BY creation DESC LIMIT 30",
        as_dict=True)
    print(f"({len(d)})")
    for r in d:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {str(r['creation'])[:16]} |")

    # 2) NUTTİES adı geçen tüm evraklar (her yıl, her doctype)
    print("\n## 'NUTTİES/NUTTIES' GEÇEN EVRAKLAR (geniş)")
    for tbl, col, datecol in [
        ("tabSales Invoice", "customer_name", "posting_date"),
        ("tabDelivery Note", "customer_name", "posting_date"),
        ("tabSales Order", "customer_name", "transaction_date"),
        ("tabQuotation", "party_name", "transaction_date"),
        ("tabPurchase Invoice", "supplier_name", "posting_date"),
    ]:
        rows = frappe.db.sql(
            f"SELECT name, {datecol} d, docstatus FROM `{tbl}` WHERE {col} LIKE '%%NUTT%%' ORDER BY {datecol}", as_dict=True)
        if rows:
            print(f"-- {tbl}: {len(rows)}")
            for r in rows:
                print(f"| {r['d']} | {r['name']} | ds={r['docstatus']} |")

    # 3) E-posta/adres referansı ile de ara (Contact/Address dynamic link)
    print("\n## İLETİŞİM/ADRES BAĞLANTILARI")
    dl = frappe.db.sql(
        """
        SELECT dl.parenttype, dl.parent, dl.link_name FROM `tabDynamic Link` dl
        WHERE dl.link_doctype='Customer' AND dl.link_name='AN 0015'
        """, as_dict=True)
    print(f"({len(dl)})")
    for r in dl:
        print(f"| {r['parenttype']} | {r['parent']} |")

    # 4) Satış faturası GL kaydı (muhasebeleşmiş mi)
    print("\n## GL KAYITLARI (ACC-SINV-2026-00006)")
    gl = frappe.db.sql(
        """
        SELECT account, debit, credit, posting_date, is_cancelled FROM `tabGL Entry`
        WHERE voucher_no='ACC-SINV-2026-00006' ORDER BY account
        """, as_dict=True)
    print(f"({len(gl)})")
    for r in gl:
        print(f"| {r['posting_date']} | {r['account']} | borç={r['debit']} | alacak={r['credit']} | iptal={r['is_cancelled']} |")

    # 5) Bu ürünün (MMV 0014) tüm satışları (başka müşterilere de)
    print("\n## MMV 0014 ÜRÜNÜNÜN TÜM SATIŞLARI (karşılaştırma)")
    s = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.customer_name, sii.qty, sii.net_rate, sii.net_amount
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE sii.item_code='MMV 0014' AND si.docstatus=1
        ORDER BY si.posting_date
        """, as_dict=True)
    print(f"({len(s)})")
    for r in s:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:40]} | {r['qty']} @ {r['net_rate']} = {r['net_amount']} |")
    return {}