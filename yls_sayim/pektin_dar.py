import frappe


def execute():
    # 1) Daraltılmış: PEKT ve PECT içeren (PEC değil) tüm PI/PR satırları
    print("## PI SATIRLARI: PEKT/PECT (dar)")
    rows = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.docstatus, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_amount
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pii.item_name LIKE '%%PEKT%%' OR pii.item_name LIKE '%%PECT%%'
           OR pii.description LIKE '%%PEKT%%' OR pii.description LIKE '%%PECT%%'
           OR pii.item_name LIKE '%%UNIPECTINE%%' OR pii.item_name LIKE '%%OBIPECT%%' OR pii.item_name LIKE '%%OBİPECT%%'
        ORDER BY pi.posting_date DESC
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} | {r['net_amount']} |")

    print("\n## PR SATIRLARI: PEKT/PECT (dar)")
    rows2 = frappe.db.sql(
        """
        SELECT pr.name, pr.posting_date, pr.docstatus, pr.supplier_name, pri.item_code, pri.item_name, pri.qty
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pri.item_name LIKE '%%PEKT%%' OR pri.item_name LIKE '%%PECT%%'
           OR pri.description LIKE '%%PEKT%%' OR pri.description LIKE '%%PECT%%'
        ORDER BY pr.posting_date DESC
        """, as_dict=True)
    print(f"({len(rows2)})")
    for r in rows2:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {r['qty']} |")

    # 2) Kimyasal tedarikçilerin TÜM 2026 alımları (pektin başka adla girmiş olabilir)
    print("\n## KİMYA TEDARİKÇİLERİNİN 2026 ALIMLARI")
    kimyasallar = frappe.db.sql(
        """
        SELECT name, supplier_name FROM `tabSupplier`
        WHERE supplier_name LIKE '%%KİMYA%%' OR supplier_name LIKE '%%KIMYA%%' OR supplier_name LIKE '%%AROMA%%'
           OR supplier_name LIKE '%%ROTEL%%' OR supplier_name LIKE '%%BİOKİM%%' OR supplier_name LIKE '%%DÖHLER%%'
           OR supplier_name LIKE '%%ENKİMYA%%' OR supplier_name LIKE '%%OZAN%%'
        """, as_dict=True)
    print(f"tedarikçi sayısı: {len(kimyasallar)}")
    for s in kimyasallar:
        print(f"| {s['name']} | {s['supplier_name']} |")

    if kimyasallar:
        kodlar = [s["name"] for s in kimyasallar]
        print("\n### Bu tedarikçilerden 2026 alımları:")
        rows3 = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.net_amount, pi.currency
            FROM `tabPurchase Invoice` pi
            INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
            WHERE pi.docstatus = 1 AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-12-31'
              AND pi.supplier IN %(k)s
            ORDER BY pi.posting_date DESC, pii.item_code
            """, {"k": kodlar}, as_dict=True)
        print(f"({len(rows3)})")
        for r in rows3:
            print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name'][:30]} | {r['item_code']} - {r['item_name']} | {r['qty']} | {r['net_amount']} {r['currency']} |")
    return {}