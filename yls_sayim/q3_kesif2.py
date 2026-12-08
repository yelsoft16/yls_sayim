import frappe


def execute():
    # 1) EUR/USD faturalar — kim, ne?
    print("## EUR/USD FATURALAR")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer, si.customer_name, si.currency,
               si.conversion_rate, si.net_total, si.grand_total, si.docstatus, si.is_return
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND si.currency IN ('EUR','USD')
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer']} | {r['customer_name'][:40]} | {r['currency']} | kur={r['conversion_rate']} | net={r['net_total']} | brüt={r['grand_total']} |")

    # Bu müşterilerin detayı
    for r in rows:
        c = frappe.db.sql("SELECT name, customer_name, territory, customer_group, tax_id FROM `tabCustomer` WHERE name=%s", r["customer"], as_dict=True)
        for x in c:
            print(f"|   KART: {x['name']} | {x['customer_name'][:45]} | terr={x['territory']} | grup={x['customer_group']} | vergi_no={x['tax_id']} |")

    # 2) Q1 kontrolü: herhangi bir sales invoice 01-01..04-30 arası (docstatus farketmez)
    print("\n## OCAK-NİSAN TÜM FATURALAR (her docstatus)")
    rows = frappe.db.sql(
        """
        SELECT docstatus, COUNT(*) n, MIN(posting_date) ilk, MAX(posting_date) son
        FROM `tabSales Invoice` WHERE posting_date < '2026-05-01' GROUP BY docstatus
        """, as_dict=True)
    if not rows:
        print("(hiç kayıt yok)")
    for r in rows:
        print(f"| ds={r['docstatus']} | {r['n']} | {r['ilk']} → {r['son']} |")

    # En eski fatura
    e = frappe.db.sql("SELECT name, posting_date FROM `tabSales Invoice` ORDER BY posting_date LIMIT 3", as_dict=True)
    print(f"## En eski 3 fatura: {[(x['name'], str(x['posting_date'])) for x in e]}")

    # 3) GF 0010 fiyat farkı satırlarının detayı (hangi faturalarda, miktar etkisi)
    print("\n## GF 0010 MAMÜL İADE FİYAT FARKI SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, si.is_return, sii.qty, sii.uom,
               sii.net_rate, sii.net_amount, sii.description
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND sii.item_code='GF 0010'
        ORDER BY si.posting_date
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:30]} | iade={r['is_return']} | qty={r['qty']} | rate={r['net_rate']} | net={r['net_amount']} |")

    # Aynı faturaların toplam satır dökümü (fiyat farkı hangi ürünle birlikte)
    for r in rows[:3]:
        det = frappe.db.sql(
            "SELECT item_code, item_name, qty, net_amount FROM `tabSales Invoice Item` WHERE parent=%s ORDER BY idx", r["name"], as_dict=True)
        print(f"-- {r['name']} satırları:")
        for d in det:
            print(f"|   {d['item_code']} | {d['item_name'][:40]} | {d['qty']} | {d['net_amount']} |")

    # 4) GG 0006 nakliye satırı
    print("\n## GG 0006 NAKLİYE SATIRI")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, sii.qty, sii.net_amount
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE sii.item_code='GG 0006' AND si.docstatus=1
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:35]} | qty={r['qty']} | {r['net_amount']} |")

    # 5) HF 0003
    print("\n## HF 0003 SATIRI")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, sii.qty, sii.net_amount
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE sii.item_code='HF 0003' AND si.docstatus=1
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:35]} | qty={r['qty']} | {r['net_amount']} |")

    # 6) Müşteri sayıları aylık
    print("\n## AYLIK AKTİF MÜŞTERİ (satış faturası olan)")
    rows = frappe.db.sql(
        """
        SELECT DATE_FORMAT(posting_date,'%Y-%m') ay, COUNT(DISTINCT customer) m
        FROM `tabSales Invoice` WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        GROUP BY ay ORDER BY ay
        """, as_dict=True)
    for r in rows:
        print(f"| {r['ay']} | {r['m']} müşteri |")

    # 7) Müşteri kartı olmayan fatura var mı (customer kaydı silinmiş?)
    print("\n## KARTI OLMAYAN MÜŞTERİLER")
    rows = frappe.db.sql(
        """
        SELECT DISTINCT si.customer, si.customer_name
        FROM `tabSales Invoice` si
        LEFT JOIN `tabCustomer` c ON c.name=si.customer
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND c.name IS NULL
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['customer']} | {r['customer_name']} |")

    # 8) Territory değerleri tam liste
    print("\n## TERRITORY TAM LİSTE")
    rows = frappe.db.sql("SELECT name, parent_territory FROM `tabTerritory` ORDER BY name", as_dict=True)
    for r in rows:
        print(f"| {r['name']} | üst={r['parent_territory'] or '-'} |")
    return {}