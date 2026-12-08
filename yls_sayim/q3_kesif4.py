import frappe


def execute():
    # 1) Aylık mutabakat (%% escape düzeltmesi)
    print("## AYLIK MUTABAKAT: ÜRÜN + DİĞER = FATURA NET")
    for ay in ("2026-05", "2026-06", "2026-07", "2026-08", "2026-09"):
        fatura_net = frappe.db.sql(
            """
            SELECT SUM(si.net_total) t FROM `tabSales Invoice` si
            WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%%Y-%%m')=%s
            """, ay, as_dict=True)[0]["t"] or 0
        satir = frappe.db.sql(
            """
            SELECT
              SUM(CASE WHEN sii.item_code NOT IN ('GF 0010','GG 0006','HF 0003') THEN sii.net_amount ELSE 0 END) urun,
              SUM(CASE WHEN sii.item_code IN ('GF 0010','GG 0006','HF 0003') THEN sii.net_amount ELSE 0 END) diger
            FROM `tabSales Invoice` si
            INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
            WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%%Y-%%m')=%s
            """, ay, as_dict=True)[0]
        u = float(satir["urun"] or 0)
        d = float(satir["diger"] or 0)
        fark = float(fatura_net) - (u + d)
        print(f"| {ay} | faturalı_net={float(fatura_net):,.2f} | ürün={u:,.2f} | diğer={d:,.2f} | fark={fark:,.2f} |")

    # 2) İade faturaları tür analizi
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
    sadece_duzeltme = []
    for r in rows:
        if r["urun_satir"] == 0 and r["diger_satir"] > 0:
            tip = "SADECE DÜZELTME"
            sadece_duzeltme.append(r)
        elif r["urun_satir"] > 0:
            tip = "ÜRÜN İADESİ"
        else:
            tip = "BOŞ?"
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:30]} | {r['net_total']:,.2f} | ürün={r['urun_satir']} düz={r['diger_satir']} | {tip} |")
    print(f"\nSADECE DÜZELTME iadeleri: {len(sadece_duzeltme)} → toplam {sum(float(x['net_total'] or 0) for x in sadece_duzeltme):,.2f}")

    # 3) Mayıs hizmet satırı
    print("\n## MAYIS HİZMET SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT sii.item_code, sii.item_name, sii.qty, sii.net_amount, si.name
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND DATE_FORMAT(si.posting_date,'%%Y-%%m')='2026-05'
          AND sii.item_code IN ('GF 0010','GG 0006','HF 0003')
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['name']} | {r['item_code']} | {r['item_name']} | qty={r['qty']} | {r['net_amount']} |")

    # 4) İade fatura miktar kontrolü: ürün iadelerinde negatif adetler
    print("\n## ÜRÜN İADELERİNİN SATIR MİKTARLARI (ilk 30)")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, sii.item_code, sii.item_name, sii.qty, sii.uom, sii.net_amount
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.is_return=1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
          AND sii.item_code NOT IN ('GF 0010','GG 0006','HF 0003')
        ORDER BY si.posting_date LIMIT 30
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:22]} | {r['item_code']} {r['item_name'][:28]} | {r['qty']} {r['uom']} | {r['net_amount']} |")

    # 5) TURNCO/DILALA fatura satırları (ne satılmış)
    print("\n## TURNCO & DILALA FATURA SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer_name, sii.item_code, sii.item_name, sii.qty, sii.uom, sii.net_amount
        FROM `tabSales Invoice` si
        INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND si.customer IN ('AT 0005','AD 0030')
        ORDER BY si.posting_date
        """, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['customer_name'][:22]} | {r['item_code']} {r['item_name'][:40]} | {r['qty']} {r['uom']} | {r['net_amount']} |")

    # 6) Diğer vergi katı / ihracat ipucu: Sales Invoice üzerinde export kolonu
    print("\n## tabSales Invoice ihracat kolonları")
    cols = frappe.db.sql("SHOW COLUMNS FROM `tabSales Invoice`", as_dict=True)
    for c in cols:
        if any(k in c["Field"].lower() for k in ("export", "ihrac", "currency", "conversion", "tax_category", "territory")):
            print(f"| {c['Field']} | {c['Type']} |")
    return {}