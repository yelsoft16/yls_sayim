import frappe


def execute():
    # 1) Aylık kapsam: fatura sayıları, brüt/iade
    print("## AYLIK KAPSAM (2026-01..09, docstatus=1)")
    rows = frappe.db.sql(
        """
        SELECT DATE_FORMAT(si.posting_date, '%Y-%m') ay,
               COUNT(*) n,
               SUM(CASE WHEN si.is_return=1 THEN 1 ELSE 0 END) iade_n,
               SUM(CASE WHEN si.is_return=0 THEN si.net_total ELSE 0 END) brut,
               SUM(CASE WHEN si.is_return=1 THEN si.net_total ELSE 0 END) iade
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        GROUP BY ay ORDER BY ay
        """, as_dict=True)
    for r in rows:
        print(f"| {r['ay']} | {r['n']} fatura | iade {r['iade_n']} | brut {r['brut']:,.2f} | iade {r['iade']:,.2f} |")

    # iptal/taslak sayısı
    x = frappe.db.sql(
        """
        SELECT docstatus, COUNT(*) n FROM `tabSales Invoice`
        WHERE posting_date BETWEEN '2026-01-01' AND '2026-09-30' GROUP BY docstatus
        """, as_dict=True)
    print(f"## docstatus dağılımı: {[(r['docstatus'], r['n']) for r in x]}")

    # para birimi dağılımı
    x = frappe.db.sql(
        """
        SELECT currency, COUNT(*) n FROM `tabSales Invoice`
        WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30' GROUP BY currency
        """, as_dict=True)
    print(f"## currency: {[(r['currency'], r['n']) for r in x]}")

    # 2) Müşteri territory dağılımı
    print("\n## TERRITORY DAĞILIMI (dönemde satışı olanlar)")
    rows = frappe.db.sql(
        """
        SELECT COALESCE(c.territory,'(BOŞ)') t, COUNT(*) n
        FROM `tabCustomer` c
        WHERE c.name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                         WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        GROUP BY t ORDER BY n DESC
        """, as_dict=True)
    for r in rows:
        print(f"| {r['t']} | {r['n']} |")

    # 3) Türkiye dışı / boş territory'li müşteriler
    print("\n## TÜRKİYE DIŞI VEYA BELİRSİZ TERRITORY")
    rows = frappe.db.sql(
        """
        SELECT c.name, c.customer_name, COALESCE(c.territory,'(BOŞ)') t, c.customer_group
        FROM `tabCustomer` c
        WHERE c.name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                         WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
          AND (c.territory IS NULL OR c.territory='' OR c.territory NOT LIKE '%Türkiye%')
        ORDER BY c.name
        """, as_dict=True)
    for r in rows:
        print(f"| {r['name']} | {r['customer_name']} | {r['t']} | {r['customer_group']} |")
    print(f"toplam: {len(rows)}")

    # 4) Adres ülkeleri (bu müşterilerde)
    print("\n## ADRES ÜLKELERİ")
    rows = frappe.db.sql(
        """
        SELECT dl.link_name, a.country, COUNT(*) n
        FROM `tabAddress` a
        INNER JOIN `tabDynamic Link` dl ON dl.parent=a.name AND dl.parenttype='Address'
        WHERE dl.link_doctype='Customer'
          AND dl.link_name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                               WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        GROUP BY dl.link_name, a.country ORDER BY a.country, dl.link_name
        """, as_dict=True)
    print(f"({len(rows)})")
    from collections import Counter
    ulke = Counter(r["country"] for r in rows)
    for u, n in ulke.items():
        print(f"| ülke={u} | {n} adres |")
    # TR dışı adresler
    for r in rows:
        if r["country"] and "TURKEY" not in (r["country"] or "").upper() and "TÜRKİYE" not in (r["country"] or "").upper():
            print(f"| DIŞI: {r['link_name']} | {r['country']} |")

    # 5) Satılan kalem grupları
    print("\n## SATILAN KALEM GRUPLARI (dönem)")
    rows = frappe.db.sql(
        """
        SELECT COALESCE(i.item_group,'(ITEM YOK)') g, COUNT(*) n, SUM(sii.net_amount) tutar
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        LEFT JOIN `tabItem` i ON i.name=sii.item_code
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        GROUP BY g ORDER BY n DESC
        """, as_dict=True)
    for r in rows:
        print(f"| {r['g']} | {r['n']} satır | {r['tutar']:,.2f} |")

    # 6) MAMÜL dışı satılan kalemler
    print("\n## MAMÜL DIŞI SATILAN KALEMLER")
    rows = frappe.db.sql(
        """
        SELECT sii.item_code, sii.item_name, COALESCE(i.item_group,'(ITEM YOK)') g, COUNT(*) n,
               SUM(sii.qty) q, sii.uom, SUM(sii.net_amount) tutar
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        LEFT JOIN `tabItem` i ON i.name=sii.item_code
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND (i.item_group IS NULL OR i.item_group <> 'MAMÜL')
        GROUP BY sii.item_code, sii.item_name, g, sii.uom
        ORDER BY tutar DESC
        """, as_dict=True)
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name'][:45]} | {r['g']} | {r['n']} | {r['q']} {r['uom']} | {r['tutar']:,.2f} |")

    # 7) Sıfır miktarlı satırlar (fiyat farkı kontrolü)
    print("\n## SIFIR MİKTARLI SATIRLAR")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, sii.item_code, sii.item_name, sii.qty, sii.net_amount
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30' AND sii.qty=0
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:28]} | {r['item_code']} {r['item_name'][:30]} | {r['net_amount']} |")

    # 8) Hizmet/nakliye benzeri satırlar
    print("\n## HİZMET/NAKLİYE BENZERİ SATIRLAR")
    rows = frappe.db.sql(
        """
        SELECT sii.item_code, sii.item_name, COUNT(*) n, SUM(sii.net_amount) tutar
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND (sii.item_name LIKE '%NAKL%' OR sii.item_name LIKE '%HİZMET%' OR sii.item_name LIKE '%FARK%'
               OR sii.item_code LIKE 'GG %' OR sii.item_code LIKE 'GM %')
        GROUP BY sii.item_code, sii.item_name
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name'][:50]} | {r['n']} | {r['tutar']:,.2f} |")

    # 9) tabCustomer ülke kolonları
    print("\n## tabCustomer ülke/territory kolonları")
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabCustomer`", as_dict=True)
    for c in cols:
        if any(k in c["Field"].lower() for k in ("country", "territory", "ulke", "export", "ihrac", "tax")):
            print(f"| {c['Field']} | {c['Type']} |")
    return {}