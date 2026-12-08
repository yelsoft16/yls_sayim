import frappe


def execute():
    # 1) Purchase Invoice Item: description'da PEKT/PEKTİN/PECTIN
    print("## PI SATIRLARINDA AÇIKLAMADA PEKT (tüm yıllar)")
    rows = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.docstatus, pi.supplier_name,
               pii.item_code, pii.item_name, pii.description, pii.qty, pii.net_amount
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pii.description LIKE '%%PEKT%%' OR pii.description LIKE '%%PECT%%'
        ORDER BY pi.posting_date DESC LIMIT 50
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        d = (r["description"] or "")[:60].replace("\n", " ")
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} | {r['qty']} | {d} |")

    # 2) Tüm PEKT item'ların TÜM PI geçmişi (yıllar)
    print("\n## PEKTIN KODLARININ TÜM PI GEÇMİŞİ")
    rows2 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_rate, pii.net_amount, pi.currency
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pii.item_code IN ('YRD 0007', 'YRD 0012', 'YRD 0027', 'YRD 0045')
        ORDER BY pi.posting_date DESC
        """, as_dict=True)
    print(f"({len(rows2)})")
    for r in rows2:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} @ {r['net_rate']} = {r['net_amount']} {r['currency']} |")

    # 3) Tedarikçi faturasında bill_no / remarks'ta pekt
    print("\n## BILL_NO/REMARKS'TA PEKT")
    rows3 = frappe.db.sql(
        """
        SELECT name, posting_date, docstatus, supplier_name, bill_no, remarks
        FROM `tabPurchase Invoice`
        WHERE bill_no LIKE '%%PEKT%%' OR remarks LIKE '%%PEKT%%' OR remarks LIKE '%%PECT%%'
        ORDER BY posting_date DESC LIMIT 30
        """, as_dict=True)
    print(f"({len(rows3)})")
    for r in rows3:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | bill={r['bill_no']} | {(r['remarks'] or '')[:50]} |")

    # 4) Purchase Receipt'te pekt
    print("\n## PURCHASE RECEIPT'TE PEKT (item adı/kod/açıklama)")
    rows4 = frappe.db.sql(
        """
        SELECT pr.name, pr.posting_date, pr.docstatus, pr.supplier_name, pri.item_code, pri.item_name, pri.qty, pri.description
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pri.item_name LIKE '%%PEKT%%' OR pri.item_name LIKE '%%PECT%%'
           OR pri.description LIKE '%%PEKT%%' OR pri.description LIKE '%%PECT%%'
           OR pri.item_code IN ('YRD 0007', 'YRD 0012', 'YRD 0027', 'YRD 0045')
        ORDER BY pr.posting_date DESC LIMIT 30
        """, as_dict=True)
    print(f"({len(rows4)})")
    for r in rows4:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} |")

    # 5) YRD 0007/0027/0045 hareketleri (2026 da dahil tüm)
    print("\n## TÜM 4 PEKTİN KODUNUN STOK HAREKETLERİ")
    rows5 = frappe.db.sql(
        """
        SELECT item_code, voucher_type, voucher_no, posting_date, actual_qty, incoming_rate, warehouse
        FROM `tabStock Ledger Entry`
        WHERE item_code IN ('YRD 0007', 'YRD 0012', 'YRD 0027', 'YRD 0045')
        ORDER BY posting_date DESC LIMIT 60
        """, as_dict=True)
    print(f"({len(rows5)})")
    for r in rows5:
        print(f"| {r['posting_date']} | {r['item_code']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']} @ {r['incoming_rate']} | {r['warehouse']} |")
    return {}