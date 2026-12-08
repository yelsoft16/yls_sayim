import frappe


def execute():
    # 1) PEKTIN kodları için TÜM docstatus (0/1/2) PI
    print("## PEKTİN KODU İÇEREN TÜM PI (docstatus 0/1/2)")
    rows = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.docstatus, pi.supplier_name, pii.item_code, pii.qty, pii.net_amount
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pii.item_code IN ('YRD 0007','YRD 0012','YRD 0027','YRD 0045')
           OR pii.item_name LIKE '%%PEC%%' OR pii.item_name LIKE '%%PEKT%%'
        ORDER BY pi.posting_date DESC
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} | {r['qty']} | {r['net_amount']} |")

    # 2) Silinen belgelerde PEC
    print("\n## SİLİNEN BELGELERDE PEC/PEKT")
    d = frappe.db.sql("SELECT deleted_name, deleted_doctype, creation, data FROM `tabDeleted Document` WHERE data LIKE '%%PEC%%' ORDER BY creation DESC LIMIT 30", as_dict=True)
    print(f"({len(d)})")
    for r in d:
        nm = ""
        try:
            import json
            data = json.loads(r["data"])
            nm = data.get("item_name") or data.get("supplier_name") or ""
        except Exception:
            pass
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {nm[:60]} | {str(r['creation'])[:16]} |")

    # 3) Journal Entry / Payment'te PEC (nakit alım olabilir)
    print("\n## JOURNAL ENTRY'DE PEC")
    je = frappe.db.sql("SELECT name, posting_date, docstatus, user_remark FROM `tabJournal Entry` WHERE user_remark LIKE '%%PEC%%' OR user_remark LIKE '%%PEKT%%' LIMIT 20", as_dict=True)
    print(f"({len(je)})")
    for r in je:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {(r['user_remark'] or '')[:60]} |")

    # 4) Purchase Receipt tüm docstatus
    print("\n## PURCHASE RECEIPT PEKT (0/1/2)")
    pr = frappe.db.sql(
        """
        SELECT pr.name, pr.posting_date, pr.docstatus, pr.supplier_name, pri.item_code, pri.item_name, pri.qty
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pri.item_code IN ('YRD 0007','YRD 0012','YRD 0027','YRD 0045')
        ORDER BY pr.posting_date DESC LIMIT 20
        """, as_dict=True)
    print(f"({len(pr)})")
    for r in pr:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} | {r['qty']} |")

    # 5) 2026'da tüm YARDIMCI MALZEME grubundan yapılan alımlar (pektin benzeri)
    print("\n## 2026 YARDIMCI MALZEME GURUBU ALIMLARI (ilk 60)")
    ya = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_amount, pi.currency
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        INNER JOIN `tabItem` i ON i.name = pii.item_code
        WHERE pi.docstatus=1 AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-12-31'
          AND i.item_group = 'YARDIMCI MALZEME'
        ORDER BY pi.posting_date, pii.item_code LIMIT 60
        """, as_dict=True)
    print(f"({len(ya)})")
    for r in ya:
        print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} | {r['net_amount']} {r['currency']} |")
    return {}