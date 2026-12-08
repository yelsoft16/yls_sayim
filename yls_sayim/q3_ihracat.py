import frappe


def execute():
    # 1) İki müşterinin faturalarında territory / tax_category
    print("## TURNCO & DILALA FATURA DÜZEYİ ALANLAR")
    rows = frappe.db.sql(
        """
        SELECT name, posting_date, customer_name, currency, territory, tax_category,
               total_taxes_and_charges, base_net_total, net_total
        FROM `tabSales Invoice`
        WHERE customer IN ('AT 0005','AD 0030') AND docstatus=1
        ORDER BY posting_date
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:25]} | {r['currency']} | terr={r['territory']} | vk={r['tax_category']} | kdv={r['total_taxes_and_charges']} |")

    # 2) Diğer faturaların territory/tax_category dağılımı
    print("\n## TÜM DÖNEM FATURA territory DAĞILIMI")
    rows = frappe.db.sql(
        """
        SELECT si.territory, si.tax_category, si.currency, COUNT(*) n
        FROM `tabSales Invoice` si
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        GROUP BY si.territory, si.tax_category, si.currency ORDER BY n DESC
        """, as_dict=True)
    for r in rows:
        print(f"| terr={r['territory']} | vk={r['tax_category']} | {r['currency']} | {r['n']} fatura |")

    # 3) Müşteri kartlarında tax_category dağılımı
    print("\n## MÜŞTERİ KARTI tax_category DAĞILIMI")
    rows = frappe.db.sql(
        """
        SELECT COALESCE(tax_category,'(BOŞ)') vk, COUNT(*) n FROM `tabCustomer`
        WHERE name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                       WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        GROUP BY vk
        """, as_dict=True)
    for r in rows:
        print(f"| {r['vk']} | {r['n']} |")

    # 4) Tax Category detayı (İhracat var mı?)
    print("\n## TAX CATEGORY KAYITLARI")
    rows = frappe.db.sql("SELECT name FROM `tabTax Category` ORDER BY name", as_dict=True)
    for r in rows:
        print(f"| {r['name']} |")

    # 5) İhracat ipuçları: Company'de export ayarları, diğer belgeler
    print("\n## MÜŞTERİ 'Satış İşlemleri' DETAY")
    c = frappe.db.sql("SELECT * FROM `tabCustomer` WHERE name='AT 0005'", as_dict=True)
    if c:
        for k, v in sorted(c[0].items()):
            if v not in (None, '', 0, 0.0):
                print(f"| {k} = {str(v)[:80]} |")

    # 6) Bu 2 müşterinin tüm belgeleri
    print("\n## AT 0005 / AD 0030 DİĞER BELGELERİ")
    for tbl, col, dcol in [
        ("tabSales Order", "customer", "transaction_date"),
        ("tabDelivery Note", "customer", "posting_date"),
        ("tabQuotation", "party_name", "transaction_date"),
        ("tabPayment Entry", "party", "posting_date"),
    ]:
        rows = frappe.db.sql(
            f"SELECT name, {dcol} d, docstatus FROM `{tbl}` WHERE {col} IN ('AT 0005','AD 0030') ORDER BY {dcol}",
            as_dict=True)
        print(f"-- {tbl}: {len(rows)}")
        for r in rows:
            print(f"|   {r['d']} | {r['name']} | ds={r['docstatus']} |")

    # 7) İhracat benzeri müşteri grubu veya territory kullanımı
    print("\n## MÜŞTERİ GRUPLARI (dönem)")
    rows = frappe.db.sql(
        """
        SELECT COALESCE(c.customer_group,'(BOŞ)') g, COUNT(*) n FROM `tabCustomer` c
        WHERE c.name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                         WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        GROUP BY g
        """, as_dict=True)
    for r in rows:
        print(f"| {r['g']} | {r['n']} |")
    return {}