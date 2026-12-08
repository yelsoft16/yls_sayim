import frappe
import re


def execute():
    # 1) TURNCO & DILALA tam kart + adres + base tutarlar
    print("## ŞÜPHELİ YABANCI MÜŞTERİLER")
    for kod in ("AT 0005", "AD 0030"):
        c = frappe.db.sql(
            "SELECT * FROM `tabCustomer` WHERE name=%s", kod, as_dict=True)
        if c:
            x = c[0]
            print(f"### {kod} | {x['customer_name']} | grup={x['customer_group']} | terr={x['territory']} | vergi={x.get('tax_id')} | vergi_kat={x.get('tax_category')}")
        adr = frappe.db.sql(
            """
            SELECT a.name, a.country, a.city, a.address_line1 FROM `tabAddress` a
            INNER JOIN `tabDynamic Link` dl ON dl.parent=a.name AND dl.parenttype='Address'
            WHERE dl.link_doctype='Customer' AND dl.link_name=%s
            """, kod, as_dict=True)
        print(f"| adres sayısı: {len(adr)}")
        for a in adr:
            print(f"|   {a['name']} | {a['country']} | {a['city']} | {(a['address_line1'] or '')[:40]} |")
        inv = frappe.db.sql(
            """
            SELECT name, posting_date, currency, net_total, base_net_total, grand_total, base_grand_total, docstatus
            FROM `tabSales Invoice` WHERE customer=%s
            """, kod, as_dict=True)
        for i in inv:
            print(f"|   {i['posting_date']} | {i['name']} | ds={i['docstatus']} | {i['currency']} | net={i['net_total']} | base_net={i['base_net_total']} | brüt={i['grand_total']} | base_brüt={i['base_grand_total']} |")

    # 2) Yabancı isim kalıpları taraması
    print("\n## YABANCI İSİM KALIP TARAMASI (dönem müşterileri)")
    musteri = frappe.db.sql(
        """
        SELECT DISTINCT c.name, c.customer_name FROM `tabCustomer` c
        WHERE c.name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                         WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        """, as_dict=True)
    kalip = re.compile(r"(LLC|L\.L\.C|\bBV\b|B\.V|GMBH|G\.M\.B\.H|\bINC\b|\bA/S\b|SARL|S\.A\.R\.L|SPA\b|SP\.Z|\bOOO\b|TRADING|AGRO|EXPORT|IMPORT|INTERNATIONAL|OVERSEAS|GROUP\b)", re.IGNORECASE)
    sup = []
    for m in musteri:
        if kalip.search(m["customer_name"] or ""):
            sup.append(m)
            print(f"| {m['name']} | {m['customer_name']} |")
    print(f"şüpheli: {len(sup)}")

    # 3) Dönemde adresi olan müşteri sayısı
    n = frappe.db.sql(
        """
        SELECT COUNT(DISTINCT dl.link_name) c
        FROM `tabAddress` a INNER JOIN `tabDynamic Link` dl ON dl.parent=a.name AND dl.parenttype='Address'
        WHERE dl.link_doctype='Customer'
          AND dl.link_name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                               WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
        """, as_dict=True)[0]["c"]
    print(f"\n## Adresi olan dönem müşterisi: {n}")

    # 4) Aylık ÜRÜN vs HİZMET mutabakatı
    print("\n## AYLIK MUTABAKAT: ÜRÜN + DİĞER = FATURA NET")
    servis_kodlar = ("GF 0010", "GG 0006", "HF 0003")
    for ay in ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09"):
        fatura_net = frappe.db.sql(
            """
            SELECT SUM(si.net_total) t FROM `tabSales Invoice` si
            WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%Y-%m')=%s
            """, ay, as_dict=True)[0]["t"] or 0
        satir = frappe.db.sql(
            """
            SELECT
              SUM(CASE WHEN sii.item_code NOT IN ('GF 0010','GG 0006','HF 0003') THEN sii.net_amount ELSE 0 END) urun,
              SUM(CASE WHEN sii.item_code IN ('GF 0010','GG 0006','HF 0003') THEN sii.net_amount ELSE 0 END) diger
            FROM `tabSales Invoice` si
            INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
            WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%Y-%m')=%s
            """, ay, as_dict=True)[0]
        u = float(satir["urun"] or 0)
        d = float(satir["diger"] or 0)
        fark = float(fatura_net) - (u + d)
        print(f"| {ay} | faturalı_net={float(fatura_net):,.2f} | ürün={u:,.2f} | diğer={d:,.2f} | fark={fark:,.2f} |")

    # 5) İade faturalarının türleri: ürün satırlı vs sadece düzeltme
    print("\n## İADE FATURALARI: ÜRÜN SATIRI VAR MI?")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, si.net_total,
               SUM(CASE WHEN sii.item_code NOT IN ('GF 0010','GG 0006','HF 0003') THEN 1 ELSE 0 END) urun_satir,
               SUM(CASE WHEN sii.item_code IN ('GF 0010','GG 0006','HF 0003') THEN 1 ELSE 0 END) diger_satir
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.is_return=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        GROUP BY si.name, si.posting_date, si.customer_name, si.net_total
        ORDER BY si.posting_date
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        tip = "SADECE DÜZELTME" if (r["urun_satir"] == 0 and r["diger_satir"] > 0) else ("ÜRÜN+İADE" if r["urun_satir"] > 0 else "?")
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:28]} | {r['net_total']:,.2f} | ürün_satır={r['urun_satir']} | düzeltme={r['diger_satir']} | {tip} |")

    # 6) Mayıs'ta düzeltme var mı
    print("\n## MAYIS HİZMET SATIRI KONTROLÜ")
    rows = frappe.db.sql(
        """
        SELECT sii.item_code, sii.item_name, sii.qty, sii.net_amount
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%Y-%m')='2026-05'
          AND sii.item_code IN ('GF 0010','GG 0006','HF 0003')
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name']} | {r['net_amount']} |")

    # 7) Tüm dönem müşteri listesi ile tax_id boşluk kontrolü (ilk 50 boş olan)
    print("\n## VERGİ NO'SU BOŞ MÜŞTERİLER (dönem)")
    rows = frappe.db.sql(
        """
        SELECT c.name, c.customer_name FROM `tabCustomer` c
        WHERE c.name IN (SELECT DISTINCT customer FROM `tabSales Invoice`
                         WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30')
          AND (c.tax_id IS NULL OR c.tax_id='')
        ORDER BY c.name LIMIT 60
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['name']} | {r['customer_name'][:60]} |")
    return {}